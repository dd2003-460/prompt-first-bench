# TASK-PLAN-CLOSEDLOOP: 闭环研究 agent 系统 — 严格计划制定（交付 cc 执行）

# origin: ai
- 派发: 2026-12-07, Lead 会话
- 执行者: arena agent mode（本仓 prompt-first-bench）
- 交付给: cc ralph stage 模式（Stop hook 强制过 gate）

## [任务]

为本仓的"闭环研究 agent 系统"补齐两个已确认的真缺口，制定一份**尽可能严格、完整、带机器可验验收标准**的执行计划。你不执行实现，你产出计划本身（任务卡集合），由 cc 按计划跑。

两个缺口（Lead 已核，勿重新论证）：
1. **缺口跨轮持久化**：judge/门禁发现的缺口现在散在各 run 回执和分解文档里，没有全局可查的缺口注册表。后果：新一轮 rework 看不到历史 run 留下的缺口，同一个坑踩第二次。要做：缺口 schema（来源 run/节点/类型/状态/是否已 rework/lineage）+ 全局台账 + rework 前强制查台账的机制。
2. **记忆写入裁决**：D 11-19 定的架构——检索层可纯 hook，写入裁决需要模型参与。该机制未落地。要做：写入裁决协议（什么证据允许写入长期记忆、谁裁决、冲突如何消解）+ 写入 lineage 日志（CPB 式：写入→暴露→后续采纳，可回放验证某次写入真的改变了后续行为）。

## [背景]（最小事实，细节自己读仓库）

- 本仓 pfb 是 autoresearch 主仓：`experiments/stage-ablation/` 有 T0 系列 run（T22/T24/T26/T27/T35），`tools/aris/` 是 ARIS 工具套件（run_state.py/watchdog.py/review_gate.py/iteration_log.py/provenance.py + 5 个审计 prompt）。
- 判分器在另一仓 decomp-bench（github dd2003-460/decomp-bench，只读引用，不修改）：`bench/scripts/judge-structure.py` + `judge-value.py`，按 gold 节点 ID 精确匹配，回执 JSON 带逐节点缺口标注。
- cc ralph stage 模式基建已就位（本仓）：`.claude/settings.json` 有 Stop hook，`~/.claude/hooks/cc-ralph-stop.py` 读 `CC_RALPH_STATE_FILE` 指向的 cc-state.json（`stages[]` + `current_index`），每轮 Stop 注入 `~/.hermes/.stage-gate/stages/<stage>.json` 的 reminder+gate。
- 参考先例（读它们的设计，别抄结构）：CPB/CPB-Live (arXiv:2609.30813) 的写入→暴露→采纳 lineage；TAG (arXiv:2604.18206) 的训练无关记忆控制环。
- 已知约束：本地 27b（qwen3.8-27b-mtp, 127.0.0.1:8787）是主力执行模型，不改权重；web_search 禁用；免费通道优先。

## [交付物]（全部落盘本仓，文件不存在=任务未完成）

`tasks/closed-loop-agent/plan/` 下：
1. `PLAN.md` — 总计划：目标分解（正交子项）、依赖图、每个子项的 ROI 量级估算、失败降级路径。≤150 行。
2. `task-card-<n>-<name>.md`（n=1..N）— 每张任务卡**自包含**，cc 执行时任务卡=唯一指令来源。每张卡必须含：
   - [目标] 一句话
   - [输入] 精确文件路径（cc 只读卡内列出的文件，不漫游）
   - [步骤] 可执行步骤（命令级）
   - [验收标准] **机器可验**：每条 = 一个可跑的 shell/python 命令或一个可 grep 的文件特征，pass/fail 二元判定，不写"合理""完整"这类主观词
   - [边界] 明确写"不 push / 不碰远端 / 不改 <文件列表>"
   - [回执] 完成后写 `tasks/closed-loop-agent/receipts/<n>.json`，schema 见下
3. `receipt-schema.json` — 回执 schema：`{task_id, stage, verdict: pass|fail, checks: [{id, cmd_or_grep, expected, actual, pass}], files_written[], git_commits[], observed_at}`
4. `cc-state.example.json` — 给 cc ralph 的 stages 数组示例（stage 名必须与 `~/.hermes/.stage-gate/stages/` 现有定义对齐，或显式声明需要新建哪个 stage 定义 JSON 及其内容）

## [计划的严格性要求]（这是本任务的核心验收，Lead 按此审你的计划）

- **每个任务卡的验收标准 100% 机器可验**——Lead 会逐条跑你的验收命令，跑不通的计划打回
- **正交性**：子项间输入/输出重叠 <30%，重叠处显式声明
- **完备性自检**：两个缺口各自的"做完判据"（什么状态算缺口已闭合）必须写明，且能机器检查
- **可重入**：cc 中断后续跑不依赖内存态（每步产物落盘）
- **git 边界**：cc 只做 add/commit，绝不 push（历史教训：cc 曾越权 push）
- **不造轮子**：先用仓库里现成的（tools/aris/ 的 provenance.py/iteration_log.py 等），复用 > 新建，新建必须给理由
- **成本意识**：每个任务标预估 token/时间量级；>30min 的任务必须再拆

## [约束]

- 中文；每条设计决策标 conf(0-1)；引用的仓库文件先读再引（给行号）
- 不确定的事实标 [待核验]，不编
- PLAN.md ≤150 行；单张任务卡 ≤80 行
- 不修改本仓任何现有文件，只写 `tasks/closed-loop-agent/` 下新文件

## [长度]

PLAN.md ≤150 行；任务卡总数建议 4-8 张（太少=粒度太粗 cc 跑不完，太多=碎片化）

## [落盘约束]

文件不存在=任务未完成，Lead 不验收。完成后在 `tasks/closed-loop-agent/PLAN.md` 头部加一行 `STATUS: DELIVERED <ISO8601>`。

## 状态勘误（2026-12-09 Lead 核验）
- 12-07 13:10 派发的 arena 计划**从未执行**：git ls-remote origin 'arena/*' 最新分支停在 11-28（f8477718），无 12-07 之后的会话分支；plan/ 目录空。不是"在跑未回"，是无痕。
- 处置：不重派（主线未到可发表里程碑，重派不过新战线立项关）。待主线里程碑后与 #61-64 批次一起重查。
