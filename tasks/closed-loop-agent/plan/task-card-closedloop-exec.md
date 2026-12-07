# 任务卡：closed-loop-agent-system 执行（cc ralph stage 模式）

# origin: ai · 2026-12-07 · Lead 签发

## 背景（一段）
pfb 闭环研究 agent 系统有两个已确认缺口：①缺口跨轮不持久（同一坑可能踩两次）②记忆写入无裁决（什么证据能写长期记忆没人管）。本任务卡补这两个缺口。单执行线，你串行做完三个阶段。

## 硬性边界（违反=失败）
- 只在 `/Users/a1-6/Desktop/workspace/pfb` 仓内工作；git 只许 `git add` + `git commit`，**禁止 `git push`、禁止碰任何远端**
- 不碰 decomp 仓、不碰 `~/.hermes`、不碰 persona-advisor 的 cron 配置
- 不读本卡以外的项目文档做"参考"（本卡是唯一指令来源；卡内给的冻结材料可直接用）
- 每阶段结束把 `cc-state.json` 的 `current_index += 1` 并在 `history` 追加 `{stage, evidence}`，evidence 必须是可验证 handle（文件路径/exit code/输出片段）
- 卡住（不确定方向/判据跑不通）→ 写 `tasks/closed-loop-agent/bus/cc-to-lead.md` 说清卡点+你的候选方案，不要硬猜

## 冻结材料（已核，勿重跑勿质疑）
- 现存缺口台账：`modules/G-think-mechanism/rsi-pilot/gap-registry.yaml`，14 条缺口（G1-G14）+ discarded 2 条。字段：`id/node/statement/why_unrefutable/settles_with/status/retrieval_attempts/confidence_ceiling`，部分条目另有 `registered/title/evidence/rule/resolution/settled/refs`。status 取值见过：frontier/open/resolved/partially_resolved/superseded/settled。
- 本地 LLM API：`http://127.0.0.1:8787/v1/chat/completions`，model=`qwen3.8-27b-mtp`（OpenAI 兼容 chat completions 格式），已探活可用。
- judge 回执分布：pfb 仓 `bench/**/receipt*.json` + decomp 仓 `bench/runs/two-layer/judge-receipts/*.json`（后者只读引用，不写）。
- 军师脚本：`modules/G-think-mechanism/persona-advisor/advisor_wake.py`，`board_fingerprint()` 函数当前指纹=ACTIVE.md sha + 两仓 git HEAD；支持 `--force` 无视指纹强制唤醒。

## 阶段 02-design：schema 扩展 + 写入裁决协议
产出两个文件：
1. `tasks/closed-loop-agent/registry/schema-extended.md`：在冻结材料字段基础上**只增不改**的 schema 扩展定义。必须新增：`rework`（对象：`{attempted: bool, at_run: str, result: str}`，语义=该缺口是否已触发过重做）、`rework_attempts`（int 计数）。写清每个新字段的类型/必填性/缺省值，以及向后兼容说明（旧条目无新字段=合法）。
2. `tasks/closed-loop-agent/registry/memory-write-protocol.md`：记忆写入裁决协议。必须包含：
   - 长期记忆边界定义：pfb 仓 `memory/` 目录 + 全局 `~/.hermes/memories/MEMORY.md`（边界暂定，标 [D 可裁]）
   - 裁决输入格式（候选记忆文本 + 证据引用列表）、输出格式（`{verdict: allow|reject, reason: str}`）
   - 裁决者=本地 27b（8787 API），裁决 prompt 的设计原则（证据不足必须 reject，宁缺毋滥）
   - 冲突消解规则：新旧记忆矛盾时，新证据更强（更多 refs/更新鲜）→ 新胜；强度相当 → reject 新的并登记冲突
   - 3 个 worked example（1 个 allow + 2 个 reject），每个含候选文本/证据/期望裁决/理由
   - 回滚方式：两文件均为新增，回滚=删除
验证：两文件落盘 + 各改动项有回滚方式（=删文件）+ 字段正交（rework 字段不依赖 protocol 内容）。

## 阶段 04-verify：四个组件 + 机器判据
1. **A3 门禁** `tasks/closed-loop-agent/registry/rework-gate.py`：CLI `python3 rework-gate.py <node-prefix>`，扫 rsi-pilot/gap-registry.yaml 中 node 以该前缀开头的缺口；存在 status∈{open,partially_resolved,frontier} 且无 `rework.attempted=true` 的条目 → 打印命中条目并 exit 1；否则 exit 0。
   判据（必须实跑贴输出）：负例=选一个有 open 缺口的前缀（如 `q9-budget-scan`）→ exit 1；正例=造一个临时 yaml（copy 原文件到 /tmp，把某 open 条目加 rework.attempted=true，脚本支持 `--registry <path>` 参数指过去）→ exit 0。
2. **B2 裁决执行器** `tasks/closed-loop-agent/registry/adjudicate.py`：CLI `python3 adjudicate.py <candidate.json>`，candidate.json=`{candidate: str, evidence: [str]}`；调 8787 API 按 protocol.md 的裁决原则出 `{verdict, reason}` JSON 并打印。
   判据：protocol.md 的 3 个 worked example 各落一个 candidate.json，实跑，裁决与期望一致 3/3（不一致→调 prompt 重试，最多 2 次，仍不一致写 cc-to-lead.md）。
3. **B3 lineage** `tasks/closed-loop-agent/registry/lineage.jsonl`（每行 `{event_id, ts, write_id, target_file, content_sha, exposure_runs: [str]}`）+ `replay-lineage.py`：CLI `python3 replay-lineage.py <write_id>`，打印该写入的引用链（exposure_runs 非空=被采纳；空=显式输出"未被采纳"）。
   判据：造 2 条 lineage 记录（1 条 exposure_runs 非空、1 条空），回放两条，输出分别为引用链和"未被采纳"。
4. **C1 judge 钩子** `tasks/closed-loop-agent/registry/register-from-receipt.py`：CLI `python3 register-from-receipt.py <receipt.json> [--dry-run]`，解析回执中失败/缺口项（receipt 的 checks/metrics 里非通过项，或 kind 含 structure 且 score<1 的节点），生成符合扩展 schema 的新条目（id 接续 G15+，status=open，evidence 引回执路径）追加到 rsi-pilot/gap-registry.yaml；`--dry-run` 只打印不落盘。
   判据：拿 `bench/rubric-v3/ablation/formal-matrix/blind-eval/blind-eval-dual-judge-receipt.json` 跑 `--dry-run` 贴输出（该回执有 cohen_kappa=0.0 的退化项，应至少识别 1 条）；再正式跑一次 → grep 新 id 出现在 yaml 里；最后把这次正式跑追加的测试条目从 yaml 删掉（留 dry-run 记录即可，台账不留测试垃圾）。
每完成一个组件 commit 一次（message 带组件名）。

## 阶段 05-accept：接线 + 端到端
1. **D 接线**：改 `advisor_wake.py` 的 `board_fingerprint()`，追加两个文件的 sha256：`modules/G-think-mechanism/rsi-pilot/gap-registry.yaml` 和 `tasks/closed-loop-agent/registry/lineage.jsonl`（文件不存在时该部分指纹记 `missing`，不崩）。回滚=git revert 该 commit。
   判据：`python3 advisor_wake.py --force` 跑通（FAIL 也算跑通，看输出）；生成的 `runs/advisor-*.md` 里 grep 到 registry 或缺口相关内容（军师 prompt 若需加一行"附：缺口台账当前 open 数=N"，可最小改动 prompt 拼接处）。
2. **端到端冒烟**：造一个假回执 json（kind=structure-judge-receipt, score=0.3, 含 1 个失败节点）→ `register-from-receipt.py` 正式入册 → `rework-gate.py <该节点前缀>` → 应 exit 1。贴三步输出。冒烟产生的台账条目保留（这是真功能演示数据），在 cc-to-lead.md 里标注该条目 id 供 Lead 决定是否清。
3. 全部完成后把 `cc-state.json` 的 `active` 置 false，写 `tasks/closed-loop-agent/bus/cc-to-lead.md`：summary（做了什么/关键数据/遗留问题/建议下一步）。

## 完成定义
三阶段全过 gate，commit 链完整，cc-to-lead.md 落盘。没有这些=没完成。
