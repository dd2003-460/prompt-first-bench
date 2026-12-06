# persona-advisor 运维 note — 设计机制 / 代码接口 / 调用关系 / 修复手册

# origin: ai · 2026-11-29
> D 指令："这是意外用咒语产生的运行，详细讲解设计机制和代码接口、调用关系，免得崩了不好修。"
> 本文件是崩了之后的唯一修复入口。README.md 讲"为什么"，本文件讲"怎么修"。

## 0. 一句话

一个 30 分钟心跳的本地军师：Hermes cronjob 定时唤醒脚本 → 盘面没变就静默退出（零成本）→ 盘面变了就把"人格章程+盘面事实+上轮判断"喂给本地 27B → 监督判断落盘 runs/。人格无状态，持续性 = 调度 + 落盘 + 每轮注入上轮判断。

## 1. 起源（为什么它存在）

persona-boot 系列实验（questioning-bench/，11-29）验证了最小咒语 = 目标 + 计划 + 立场（"你对成败负责"）能生成 D 级判断。D 问"它会一直当监督者吗，我想看它稳定持续运行"→ 把一次性实验升级成常驻系统。军师监督的对象是执行者（zero）+ 整个盘面，不是 D。

## 2. 调用链（全链路，崩了按这条链逐段查）

**双驱动架构（2026-11-29 D 指令：cron 算保底，事件流当主驱动）**：
- **主驱动**：agent 每次停下 → stop_hook.py（pre_verify seam）内部转发 payload → `advisor_tap.py` 追加 `events.jsonl` → 5min cronjob 跑 wake，有未消费事件就唤醒军师当决策者
- **保底**：30min cronjob 盘面心跳（指纹变才发言）——事件流断了（tap 挂/stop_hook 改坏）时保底还在

```
[事件流·主驱动]
  任意 agent 会话停下（pre_verify 触发）
    └─ stop_hook.py main() 开头转发 payload（fail-open 子进程调用，2s 超时，异常吞掉）
       └─ advisor_tap.py：final_response(≤4000字)+changed_paths(≤20) → events.jsonl
          （去重相邻相同事件；滚动上限 200 条；微秒级，绝不阻塞停止流程）
[唤醒·双 cronjob 共用同一脚本]
[1] Hermes gateway（常驻，auto-restart-gateway.sh 每 5min 拉起）
     ├─ cronjob "persona-advisor-events" (job_id 3e6abd1031c7) every 5m  ← 主驱动
     └─ cronjob "persona-advisor-wake"   (job_id 2709168d00c0) every 30m ← 保底
        都 → [2] ~/.hermes/scripts/persona-advisor-wake.sh
             exec /opt/homebrew/bin/python3 <BASE>/advisor_wake.py
             └─ [3] advisor_wake.py（<BASE> = pfb/modules/G-think-mechanism/persona-advisor/）
                  ├─ board_fingerprint()   读 ACTIVE.md + 两仓 git HEAD
                  ├─ unconsumed_events()   读 events.jsonl 水位后事件（水位=state.last_event_ts，ts 比较）
                  ├─ 指纹==state 且 无新事件 且 非 --force → sys.exit(0) 静默
                  ├─ 组装 prompt（charter + ACTIVE.md + 24h commits + 事件流(≤6条,各≤1200字) + 上轮判断前3000字）
                  ├─ [4] POST http://127.0.0.1:8787/v1/chat/completions
                  │      model=qwen3.8-27b-mtp · temperature=0.0 · max_tokens=8192 · timeout=300s
                  │      （8787 = vLLM 容器，双层自动恢复：docker restart=always + watchdog 每分钟）
                  │      3 次重试，空 content 也算失败（thinking 模型偶发只吐 reasoning tokens）
                  ├─ 成功 → runs/advisor-<ts>.md（含 events_consumed 计数）+ state.json 推进指纹+事件水位
                  └─ 失败 → runs/advisor-<ts>.FAIL.md（含完整 prompt 留痕）+ exit 1
                            state.json 不动 → 事件未消费 → 下轮自动重试
```

外部依赖（任一挂了系统就静默/失败，不会污染数据）：
- Hermes gateway 活着（cronjob 才跑）
- 8787 vLLM 活着（判断才产出；挂了写 FAIL 留痕，不烧脏数据）
- stop_hook.py 活着且含 tap 转发段（事件流才有源头；它挂了 → 只剩 30min 保底）
- 两仓 git 可读（指纹/commits 来源；读不到标 unknown，不崩）
- ACTIVE.md 存在（盘面；不存在则指纹只剩 HEAD，不崩）

## 3. 代码接口（advisor_wake.py，138 行，2026-11-29 终版 @1d60d3a25 之后）

### 常量（改参数只改这里）
| 常量 | 值 | 说明 |
|---|---|---|
| BASE | 脚本所在目录 | runs/state/charter 都相对它 |
| WS | /Users/a1-6/Desktop/workspace | 工作区根 |
| API | 127.0.0.1:8787/v1/chat/completions | 本地 vLLM |
| MODEL | qwen3.8-27b-mtp | 军师大脑 |
| REPOS | pfb + D1-persona-align | 指纹/commits 来源，扩仓改这里） |
| temperature | 0.0 | **必须 0**：0.3 时同盘面结论震荡（推进↔打转翻转实证） |
| max_tokens | 8192 | **必须 ≥8k**：thinking tokens 挤占，2048 时正文被截（finish_reason=length 实证） |

### 函数
- `board_fingerprint()` → str：`sha256(ACTIVE.md)|pfb:<HEAD>|D1-persona-align:<HEAD>`。指纹变 = 盘面变 = 该发言。
- `recent_commits()` → str：两仓 24h commit（各取前 30 行）。军师看执行者动作的事实源。
- `prev_judgment()` → str：runs/ 里**最后一个** advisor-*.md（不含 .FAIL.md，glob 不匹配）前 3000 字。连续性来源。
- `unconsumed_events()` → list：events.jsonl 中 `ts > state.last_event_ts` 的事件。水位用 ts 比较（不用行数）——tap 的 200 条滚动截断会重置行数，ts 不受影响。
- `events_block(events)` → str：最近 ≤6 条事件格式化进 prompt（每条 final_response ≤1200 字、changed_paths ≤8）。
- `call_advisor(prompt)` → str：POST 3 次重试；content 为空/None 抛 ValueError 计入重试。
- `main()`：门控（指纹+事件双维）→ 组装 → 调用 → 落盘。`--force` 无视指纹强制唤醒（调试用）。

### advisor_tap.py（事件采集端，~95 行）
- 输入：stdin JSON（stop_hook 转发的 payload）。**兼容三种形态**（2026-11-29 修：初版只读顶层，真实 shell-hook 形态嵌在 extra 里 → 事件静默全丢）：① 顶层 `final_response`/`changed_paths` ② `extra.final_response`/`extra.changed_paths`（shell-hook stdin 形态）③ 兜底取 `conversation_history`（顶层或 extra 内）最后一条 assistant 消息
- 输出：追加 `events.jsonl` 一行 `{ts, final_response(≤4000), changed_paths(≤20)}`
- 不变式：任何异常 exit 0（fail-open，绝不阻塞 agent 停止流程）；相邻相同 final_response 去重；滚动上限 200 条；空 payload（无 fr 无 cp）直接拒绝
- 挂载点：`stop_hook.py` main() 开头（payload 解析后），子进程调用 2s 超时，异常吞掉。**改 stop_hook.py 时别删这段**（删了 = 事件流断，只剩 30min 保底）

### 状态文件格式
- `state.json`：`{fingerprint, last_run, last_output, last_event_ts}`。删掉 = 下轮必触发一次 + 重放全部未截断事件。
- `events.jsonl`：事件流（tap 写、wake 读）。删掉 = 事件流清零（无损，只是丢历史事件）。
- `runs/advisor-<YYYYmmdd-HHMMSS>.md`：头部带 board_fp + events_consumed（可审计"这轮判断基于什么盘面+几件事件"）。
- `runs/advisor-<ts>.FAIL.md`：失败留痕，含完整 prompt（重放用）。
- `wake.log` / `wake.err.log`：launchd 时代遗留，现在 cronjob 模式下基本空，可忽略。

## 4. 已知故障模式 + 修复（按踩坑顺序，都是实证过的）

1. **launchd 全断（TCC）**：本机 launchd 进程树访问 ~/Desktop 一律 `Operation not permitted`（python/bash 都被拦）。**别再用 launchd 跑它**（plist 已停用改名 .disabled-tcc）。连带发现 d-observer 的 launchd 同死，待 D 手动授权（系统设置→隐私与安全性→完全磁盘访问→加终端）后复活。
2. **crontab 写入挂起**：macOS 上 `crontab -` 写入 TCC 卡死（读正常）。不用 cron。
3. **调度选型结论**：只有 Hermes cronjob 走得通（gateway 跑在用户会话里，有 Desktop 权限）。换调度器前先确认这条。
4. **空 content**：thinking 模型偶发只吐 reasoning tokens、content=None。已防御（当失败重试）。若再见到大量 FAIL 且 finish_reason=stop+空 content → 模型侧问题，查 8787。
5. **结论震荡**：temperature>0 时同盘面判断翻转。已锁 0。别"为了多样性"调回去——军师要的是判断只随事实变。
6. **正文截断**：max_tokens 太小被 thinking 挤掉。已 8192。若判断总是戛然而止 → 先查 FAIL 文件的 finish_reason。
7. **tap 只读顶层 payload（事件静默全丢）**：初版 `payload.get("final_response")` 只认顶层；真实 shell-hook 形态嵌在 `extra` 里 → 每次停止都不落事件，且无任何报错（fail-open 把 bug 也吞了）。已修：`_extract()` 兼容顶层/extra/history 三形态。**教训：fail-open 系统的"没动静"≠正常，要主动验证事件流通（§6 验证清单第 4 项）。**

## 5. 崩了怎么办（修复手册，按序执行）

```bash
# 1. gateway 活着吗（cronjob 宿主）
launchctl list | grep auto-restart; ps aux | grep -i hermes | grep -v grep | head

# 2. cronjob 活着吗（两个 job）
#    Hermes 会话内: cronjob_manage action=list → 找 persona-advisor-events (3e6abd1031c7, 主驱动)
#    和 persona-advisor-wake (2709168d00c0, 保底), 看 state/enabled/last_error
#    enabled=false → resume; 不存在 → 重建:
#    cronjob_manage create name=persona-advisor-events schedule="every 5m" no_agent=true \
#      script="persona-advisor-wake.sh" deliver=local failure_deliver=local

# 3. 手动跑一遍看真实输出（最快定位）
/opt/homebrew/bin/python3 /Users/a1-6/Desktop/workspace/pfb/modules/G-think-mechanism/persona-advisor/advisor_wake.py --force
#    WROTE: ... = 全链路通；FAIL: ... = 看错误；静默 exit 0 = 指纹没变且无新事件（正常）

# 4. 8787 活着吗
curl -s -m 10 http://127.0.0.1:8787/v1/models | head -c 100
#    空 → vLLM 容器挂了，查 docker（watchdog 每分钟自动恢复，通常自愈，等 1-2min 再试）

# 5. 看最近失败留痕
ls -lt <BASE>/runs/*.FAIL.md | head; cat 最新的（内含完整 prompt，可直接重放）

# 6. 事件流断了？（军师只靠 30min 保底在跑）
wc -l <BASE>/events.jsonl; tail -1 <BASE>/events.jsonl   # ts 是否在持续推进
grep -n "advisor_tap" /Users/a1-6/Desktop/workspace/tools/stage-gate/stage_gate/adapters/stop_hook.py
#    无匹配 → stop_hook 的 tap 转发段被删/改坏，按 OPERATIONS §3 advisor_tap 节恢复
#    有匹配但 events.jsonl 不推进 → 手动喂一条: echo '{"final_response":"test","changed_paths":[]}' | python3 <BASE>/advisor_tap.py

# 7. 指纹/水位卡住（明明有事件/盘面变了却不触发）
cat <BASE>/state.json   # 对比当前 git rev-parse HEAD 和 events.jsonl 最后 ts
rm <BASE>/state.json    # 或下轮 --force；删 state 是最小回滚点
```

回滚点：所有改动都在 pfb git 里（5be00a8d4 建系统 / 447e9d941 空content修复 / 1d60d3a25 temp=0+tokens），`git revert` 任意一个即可。cronjob 删除/重建无副作用（无状态，state.json 在磁盘）。

## 6. 验证清单（修完确认恢复）

- [ ] `advisor_wake.py --force` 输出 WROTE 且新 runs/ 文件内容正常（四段结构，无 "None"）
- [ ] 再跑一次不带 --force → 静默 exit 0（门控正常）
- [ ] cronjob list 里 persona-advisor-events + persona-advisor-wake 都 state=scheduled, enabled=true
- [ ] 事件流通：`echo '{"final_response":"verify-test","changed_paths":[]}' | python3 <BASE>/advisor_tap.py` → events.jsonl 多一行
- [ ] 事件驱动唤醒通：喂事件后跑 wake（不带 --force）→ 触发且 runs/ 头部 events_consumed ≥1
- [ ] 等一个 5min tick 后看 state.json 的 last_run/last_event_ts 是否前进（无事件无盘面变化则保持）

## 7. 设计决策记录（改之前先读，防好心改坏）

- **输入只给盘面事实+自停事件，不给执行者汇报上下文**：独立性来源（reviewing-friend 实验验证）。事件流的 final_response 是 agent 自停时的公开输出（事实），不是 Lead 的内心独白——别为了"信息更全"把 Lead 会话上下文塞进 prompt，军师变传声筒。
- **no_agent 模式**：军师只看到脚本组装的 prompt，不被 Lead 上下文污染（人格纯净）+ 零 token 开销。别改成 agent 模式"让它能自己查"——查了就不是独立监督了。
- **心跳+事件双门控**：5min 是事件轮询粒度，30min 是盘面保底粒度，都不是发言频率。别缩短心跳"让它更勤"——无事件无盘面变化时发言=噪声。
- **事件水位用 ts 不用行数**：tap 滚动截断（200 条）会重置行数；ts 单调比较天然免疫。代价是同秒多事件可能丢（tap 已去重相邻相同，实际可接受）。
- **tap 挂 stop_hook 内部而非独立 hook**：config.yaml 是保护文件（agent 不能改），stop_hook 已在同一 seam 且已持有 payload，内部转发零配置改动。代价是耦合 stop_hook——所以 tap 必须 fail-open（它崩了不能拖垮停止流程）。
- **军师的命门=自指环**（它自己两轮独立推出的）：军师/判官/被测同族 27B，环外校验缺席时墓碑检测可能失真。已登记 gap-registry G11（最便宜探针=arena 异族重判 1 个已判决 claim）。
