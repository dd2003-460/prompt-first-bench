# docs/harness — agent 系统选型与 harness 运维

> 落点：agent 系统选型调研（DSH vs super agent vs 外部方案）+ DSH Desktop 运维知识。
> 状态：调研进行中（DSH goal-ad720ac2，2026-12-08 建，256 轮额度）。收敛后本目录收口，若长出长期运行的 harness 组件再升级为独立模块。

## 索引（只列下一层）

- `20261209-agent-system-survey.md` — 三条件选型调研（stop-hook 续跑 / 多 agent 持久 team / 状态机接入）。待 DSH 侧最终对比表落盘后合并。
- 散落引用（不挪动，DSH 正在引用）：
  - `../../experiments/stage-ablation/oood-probe/v6-loop-state.md` — 军师根因/subagentEffort 修复/mech2 实验状态
  - `../../experiments/stage-ablation/oood-probe/strategist-prompt.md` — 军师 prompt
  - DSH session 日志 `~/Library/Application Support/dsh-desktop/harness/sessions/--Users-a1-6-Desktop-workspace--/session-c2154204-*/` — 一手事件流
  - `~/Library/Application Support/dsh-desktop/harness/profiles/desktop/cordis.patch.yml` — 活补丁层（maxTokens 64000，备份 .bak-20261209-223235-pre-maxtok）

## 已确认结论（2026-12-09，一手 session 日志证据）

- DSH 三条件全满足：goal-round-driver（stop-hook 等价物）/ loop-recipe3 多 agent / 原生 goal 状态机 + MCP-over-ACP 通道
- 续跑失败根因 = max-tokens 截断触发驱动器自停（README 明文），32k→64k 已修，turn 8 已 completed 收尾
- qwen4 军师路由配置就绪，待重启 DSH 生效（APPROVALS #9）
