## 2026-12-17 11:09 交接点（arena 登录阻塞，round 27 更新）
- 状态：arena.ai 浏览器无登录态（Google 登录停在邮箱输入页，无已记住账号）。
- 已备好：GitHub 分支 **arena-review-t0**（tip **819d193b**，gh REST 旁路已 push），含
  review-input/ 共 7 文件：
  - REVIEW-TASK.md（**5 问**审查任务卡：泄漏/口径/通用性/反方/**单run天花板**）
  - external-review-packet.md（结论包 + Gemini/ChatGPT 已有裁决）
  - strategist-miss2-strategy.md（军师 (a′)/(h) 修改策略）
  - evidence-condensed.txt（关键数字）
  - leak-audit.md（★ 独立无泄漏审计，四环节带 文件:行号 证据）
  - cross-arm-blindspot.md（★ 跨臂盲区分析，单 run 天花板归因）
  - chain-decision-framework.md（★ 预注册决策框架，防临场偏袒）
- 用户登录后一键执行：arena.ai/agent → New Chat → 挂载 dd2003-460/prompt-first-bench →
  切分支 arena-review-t0 → 发 prompt："读 experiments/stage-ablation/oood-probe/review-input/REVIEW-TASK.md 并按其执行（每节写完立刻 commit+push 到 ARENA-VERDICT.md）"。
- 纪律（skill arena-coding-agent-dispatch）：prompt 只指路不复述细节；任务已拆成 5 问（单轮可完成）；
  若一轮超时按 §六 拆批。
- 阻塞性质：需用户凭据（不代输密码/邮箱），非实验问题。≥2 LLM 交叉验证硬性要求已由 Gemini+ChatGPT 满足。
- 注意：arena 审查期间本地实验链仍在跑（r1/r2 臂），若 arena 先出裁决而链后出结果，
  链完成后按 REVIEW-TASK 第 5 问的语境补一次增量说明（不重开审查）。
