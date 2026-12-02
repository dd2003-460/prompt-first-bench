# 最小自动循环规格

> 替代 supervisor v1/v2 方案。核心洞察：不需要"决策引擎"，stage-gate 状态机 + 1-loop 01 分解 + USER.md 偏好权重已经是 general 决策层。缺的只是一个时钟。

## 架构（一句话）

Hermes cron 每 5 分钟跑一次 monitor 脚本（零 LLM），指纹不变则跳过，变了才唤醒 agent session。

**monitor 指纹四分量**（`~/.hermes/scripts/auto_loop_monitor.py`）：
1. 活跃 goal 列表（goal_id:idxN）——stage 推进/新 goal 时变
2. runner 死活（kill -0 RUNNERS.json 里的 PID）——进程死时变
3. runner 进度（expect_glob 匹配文件数）——每完成一个 run 时变
4. 心跳桶（epoch//1800，30 分钟一变）——兜底"活着但卡死"的 runner（不产出文件也不退出，1-3 都看不到，靠心跳强制醒来检查）

**RUNNERS.json 字段**：`{id: {pid, desc, started, expected, goal, expect_glob, on_complete}}`
- `expect_glob`：产物文件 glob，monitor 数文件数当进度
- `on_complete`：收尸时要跑的 analyze/记分命令

## 每次唤醒的动作（原子，只做一件）

```
1. 读 ~/.hermes/.stage-gate/ 下所有 *.json
   → 得到：哪些 goal 在哪个 stage，current_index 是多少

2. 判优先级（USER.md 权重：对齐0.6 / 效率 / 数学 / 拓展）：
   a. 有 runner down？（RUNNERS.json 探活）
      - 产物已齐 → 收尸：核验产物真实性（存在+非空+可被 analyze 读）→ 跑 analyze/记分
        → 更新 stage-gate current_index/context → 从 RUNNERS 移除 → commit
      - 产物不全（崩在半路）→ 自愈：setsid nohup 重启同一脚本（幂等，已完成的 skip）
        → 新 PID 写回 RUNNERS → 结束本次等下次
   b. 有 goal 卡在 06-find-next-goal？
      → 执行 1-loop 01 分解：读目标 + 偏好 → 拆子任务 → 排序 → create 新 goal
   c. 有 goal 在进行中（01-05）且无在跑 runner？
      → 推进当前 stage：按该 stage JSON 的 reminder 执行下一步
        （长任务 setsid nohup 起+PID 注册 / 短任务直接做完 / 过 gate / stage_advance）
   d. 全部 goal 完成或无活跃 goal？
      → 从 stage-gate 06 的判据里选下一个最高产投比目标
   e. 无事可做？
      → 写一行 "idle" 到 log，结束

3. 写回：
   - 更新 stage-gate JSON（current_index / context）
   - 更新 decomposition.md（任务表状态）
   - git commit（留痕）
   - 追加 log.jsonl（时间戳 + 动作 + 结果）
```

## 关键约束

- **每次唤醒 = 一个原子动作**：不贪多，做完一件就结束。5 分钟后下一次唤醒接着做。
- **状态全在磁盘**：stage-gate JSON 是唯一真相源。session 崩了/断了/压缩了，下一次唤醒从磁盘恢复，不丢状态。
- **fail-open**：任何一步出错 → 写 error 到 log.jsonl → 结束本次唤醒 → 下次重试。不阻塞整个循环。
- **不重复劳动**：唤醒后先检查上次 log 的时间戳和动作，如果上次刚做过同一件事且没新输入 → idle 跳过。
- **runner 在跑时不抢**：如果 RUNNERS.json 里有活着的 runner → 只探活不干预，idle 等下次。

## 实现方式

Hermes cron job，payload 是一段指令（不是脚本）：

```
读 ~/.hermes/.stage-gate/ 所有活跃 goal 状态。
按 SPEC.md 的优先级规则选一个动作执行。
只做一件事，做完 commit，结束。
无事可做就写 idle 结束。
```

cron 配置：
- 间隔：5 分钟
- 投递：origin（本 chat，D 能看到每次唤醒做了什么）
- 模型：qwen3.8-27b-mtp（够用，不需要更强）

## 为什么这比 supervisor 好

| | supervisor v1/v2 | 最小循环 |
|---|---|---|
| 决策来源 | 手写 tasks.json / 27b 选下一步 | stage-gate 状态机（已有） |
| 新目标生成 | 无（tasks.json 是手写的） | 1-loop 01 分解（已有） |
| 状态管理 | 自建 state.json | stage-gate JSON（已有） |
| 新增组件 | supervisor_tick.py + tasks.json + plist | 一个 cron job |
| 崩溃恢复 | 需自建 | 天然（状态在磁盘，新 session 读磁盘） |

## 验证标准

1. cron 连续 3 次唤醒，每次都做了不同的有效动作（不是 idle）
2. 杀掉 session 后下一次唤醒能从磁盘恢复继续
3. 无活跃 goal 时正确进入 idle 而不是乱做
4. 有 runner 在跑时不重复起同一 runner（探活确认）
5. runner 崩在半路时自愈重启（幂等 skip 已完成部分）

## 不做的事

- 不做 27b 决策层（v2 方案废弃）
- 不做 tasks.json 队列（stage-gate 已是队列）
- 不做 LaunchAgent（Hermes cron 原生支持）
- 不做 supervisor_tick.py（cron payload 就是 tick）
