# Supervisor 最小原型 — 设计（2026-12-02）

# origin: ai（Lead 设计，D 指令：稳定像人一样长期运行，不需要对齐机制，纯工程）

## 目标
一个常驻进程，周期性醒来，读状态 → 选下一步 → 执行 → 核验 → 更新状态。
无人值守、断点可恢复、崩溃可重启。不需要 taste/general/对齐机制。

## 为什么做不到（当前 4 个瓶颈，全是工程）
1. 无常驻进程——一切靠 chat 会话，会话断=停
2. 上下文有限——长跑必崩
3. 单点故障——Lead 是唯一大脑
4. 无自动唤醒

## 架构（v1 最小集，奥卡姆）

```
LaunchAgent (StartInterval=300s)
   └─ supervisor_tick.py  ← 短命进程，每次 tick 全新启动
        1. 读状态: supervisor/state.json（无状态=磁盘是唯一真相）
        2. 选动作: 从任务队列 tasks.json 取第一个 pending 且可脚本化的
        3. 执行:   subprocess 跑注册的脚本（工作区内，git 可回滚）
        4. 核验:   退出码 + 输出落盘
        5. 更新:   state.json 写本 tick 结果 + 追加 log.jsonl
        6. 目标完: 队列空 → 标 idle，等 Lead/D 加新任务
```

**关键设计决策（每条都有理由）**：
- **tick 短命无状态**：状态全在磁盘。进程崩了/被杀了/机器睡了，下次 tick 从磁盘恢复，零损失。
  （对比：长命 daemon 持有内存状态 = 崩一次丢一次，不稳定。）
- **每 tick 只做一个动作**：单步原子化，失败只影响这一步，log 可审计。
- **只执行"注册过的脚本"**：任务队列里每项指向一个脚本路径。没有脚本的任务标 `needs_lead` 跳过。
  v1 不让它派 subagent/调 LLM 做开放判断——那是 v2。v1 先证明"无人持续执行"成立。
- **LaunchAgent 而非 crontab**：macOS 原生，StartInterval 精确，机器重启后自动恢复。
  模式对标已信任的 vllm-watchdog（D 服务器上用同款双层恢复）。
- **锁文件防重入**：tick 开始时 flock，上一次没跑完就跳过，不并发写状态。

## 文件布局
```
pfb/tasks/autonomous-reliability/supervisor/
├── DESIGN.md              # 本文件
├── supervisor_tick.py     # tick 主体（<200 行，stdlib only）
├── tasks.json             # 任务队列: [{id, desc, script, args, status, last_run, runs}]
├── state.json             # {last_tick, last_result, idle_since, total_runs}
├── log.jsonl              # 每 tick 一行: {ts, task, rc, dur_s, note}
├── lock                   # flock 锁
└── com.a1-6.supervisor.plist  # LaunchAgent
```

## tasks.json 初始内容（吃狗粮：先跑 autonomous-reliability 自己的可脚本化任务）
1. `drift-probe`：跑 `python3 judge_drift_probe.py`（T2 漂移探针，已有脚本，幂等）
2. `aggregate`：跑 `bash scripts/aggregate-active.sh`（聚合 ACTIVE.md，幂等）
其余任务（需 LLM 判断的）不进 v1 队列。

## 验收标准（全部可机械核验）
1. 手动跑 `python3 supervisor_tick.py` 3 次：每次 log.jsonl +1 行，tasks.json 的 runs+1，rc 正确
2. `plutil -lint` 通过；`launchctl load` 后 5 分钟内 log.jsonl 自动 +1 行
3. 杀 tick 进程中途（kill -9）后下一次 tick 正常（锁释放+状态一致）
4. `launchctl unload` 可完全停止（回滚点）

## 安全边界
- 只执行 tasks.json 里注册的脚本，脚本只在工作区内
- 全部操作 git 可回滚
- 停止方式：launchctl unload（一行命令）

## v2 决策层设计（2026-12-02 补充 · "像人一样"在哪一层）

v1 证明"无人持续执行"成立；"像人一样"= 每次醒来**自己决定下一步**，不是傻跑队列。
关键立场（D 2026-12-02 判断：不需要 taste/general/对齐机制也能稳定运行）：
v2 的决策是**窄任务**——"从任务表选下一个 ROI 最高的可执行项"，不是开放式深度思考。
窄任务 27b 能做（H-spell-key 实证：判断/核验型任务咒语臂领先，选下一步正是判断型）。

v2 tick 决策循环（替换 v1 的"队列顺序"）：
```
1. 读: stage-gate 当前 goal 阶段 + 该 goal 的 decomposition.md 任务表
2. 过滤: 去掉 [完]/[阻塞] 行 → 剩可执行项
3. 排序: 27b 一次调用, 输入=可执行项列表+依赖关系, 输出=JSON {pick, reason, confidence}
   prompt 极短(判断型, 不用复杂脚手架——H 判决: 判断型阶段简单指令即可)
4. 执行: pick 指向脚本 → 同 v1 执行; 指向 subagent 任务 → 写任务卡到 inbox 等 Lead 派发
   (v2 不自派 subagent: 派发的验收/核验职责仍在 Lead, 只把"选哪个"自动化)
5. 无可选(全完/全阻塞) → 触发 06-find-next-goal: 27b 从活跃 goal 列表选下一个
   + 写立项草稿到 APPROVALS 队列(新 goal 立项=③层 Lead 决策, 留痕不阻塞)
6. 低置信(confidence<0.6)或连续 2 次选同一阻塞项 → 标 stuck, 停选该项, 记 log 等 Lead
```

稳定性保障（不靠对齐机制，靠结构）：
- 决策输入=磁盘事实(任务表行), 不是模型记忆 → 无上下文漂移
- 决策输出=单 JSON + reason → 可审计、可复算、可 diff
- stuck 熔断 → 不会无限空转烧 token
- 每 tick 决策成本 ≈ 1 次 27b 短调用(<1k token), 5min 一次 = 每天 ~288 次, 成本可忽略

## v2 预留（不在本期做）
- tick 内调 27b 做"下一步选什么"的判断（当前=队列顺序）
- 派 subagent 执行非脚本任务
- goal 间切换（06-find-next-goal 自动化）
