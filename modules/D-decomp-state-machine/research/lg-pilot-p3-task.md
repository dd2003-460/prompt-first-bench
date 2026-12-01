# 任务书：LG 移植 1-loop P3（02.5 交叉核验 + 04.5 最终复核 上图）

> 纯机械执行任务书。唯一指令来源=本文件。不要读其他项目文件做设计决策。
> 工程要求（LLM 调用/SqliteSaver/kill 时机/幂等写入/探活/确定性核验前置）= `lg-pilot-p2-task.md` §4，照抄模式，不重复列。
> 参考实现（只读抄模式）：`../lg-pilot-p2/`（P2 图，若已完成）、`../lg-pilot-phase2/`。

## 0. 交付物

目录 `modules/D-decomp-state-machine/lg-pilot-p3/`：

```
lg-pilot-p3/
├── graph025.py         # 02.5 交叉核验带环图
├── graph045.py         # 04.5 最终复核带环图
├── run.py              # driver（四场景×两图，共 8 场景）
├── output/             # 运行时产物（gitignore）
│   ├── 02.5-crosscheck-<slug>.md
│   └── 04.5-finalreview-<slug>.md
├── result-p3.json      # 八场景判定汇总
└── RESULT.md           # 人话报告
```

## 1. 图 02.5：交叉核验（graph025.py）

**输入**：02 阶段的证据工件（环境变量 `EVIDENCE_FILE` 指向固定样例 md，内含 3 条主张，每条带来源列表）。
**State**：`{claims: List[dict], reworks: int, last_fill_delta: int, trace: List[str]}`
claim = `{id, text, sources: List[str], status(ok/contradiction/single-source), explanation: str}`。

**节点**：

1. **cross-check**（LLM，唯一 LLM 节点，reviewer 模式）：
   - prompt 给证据工件全文 + 核验要求（对每条主张：来源是否独立/客观/准确，矛盾是否解释），输出严格行格式 `id<TAB>状态(ok/contradiction/single-source)<TAB>解释(一句话)`。
   - 返工轮：prompt 附加上一轮 contradiction 失败原因，重新输出全量。
   - 输出末尾追加 `continue<TAB>yes/no<TAB>理由`（停止机制 LLM 判停层，同 P2）。
   - 确定性核验：id 必须与输入工件的主张 id 一一对应（多/少/错 id 的行丢弃记 trace）；状态 ∈ 三值枚举。
2. **contradiction**（确定性）：
   - (a) 每条主张来源数 ≥2（<2 → 标 single-source）
   - (b) 独立性机械核对：来源 URL 域名去重后 ≥2（同域多 URL = 1 源，防重复计数）
   - (c) 状态为 contradiction 的主张必须有非空 explanation
   - 通过则写 `output/02.5-crosscheck-<slug>.md`（幂等按 `## [id]` section，同 P2）。
3. **gate**（确定性，停止机制三层同 P2：LLM 动态判 + 零进展护栏（连续 2 轮改善项数=0）+ 硬上限 6）：
   - 有 single-source 主张 → trace `gate:INTERRUPT`，`interrupt("arena 对抗核验(外查通道): " + ids)`（单源主张必须走外部对抗核验，图内解决不了）
   - 有失败项（contradiction 未解释）且未触发停止 → 环转（reworks+1）
   - 停止触发 → `gate:END-STOP`/`gate:END-CAP`，END
   - 否则 `gate:PASS`，END

**route**：FAIL→cross-check，保险丝 cross-check ≥6 次强制 END。

## 2. 图 04.5：最终复核（graph045.py）

**输入**：goal 全链工件（环境变量 `CHAIN_FILE` 指向固定样例 md：目标+证据+行动+结果四段）。
**State**：`{conclusions: List[dict], reworks: int, last_fill_delta: int, trace: List[str]}`
conclusion = `{id, text, refs: List[str], risk: str}`。

**节点**：

1. **final-review**（LLM，唯一 LLM 节点，反方 reviewer 模式）：
   - prompt 给全链工件 + 反方复核要求（每条结论：证据是否支持/是否超出证据范围/薄弱点），输出严格行格式 `id<TAB>结论<TAB>引用(逗号分隔工件内段落标记)<TAB>风险(一句话)`。
   - 返工轮同 P2 模式（附加失败原因）。输出末尾 `continue` 行同 P2。
   - 确定性核验：id 唯一；refs 引用的段落标记必须在输入工件中存在（引用不存在的标记 → 行标 invalid 丢弃记 trace）。
2. **regime-check**（确定性）：
   - (a) 每条结论 refs 非空（无引用 = 结论超出证据，失败）
   - (b) refs 引用的段落标记全部有效（无悬空引用）
   - (c) 风险字段非空
   - 通过则写 `output/04.5-finalreview-<slug>.md`（幂等同上）。
3. **gate**（确定性，停止机制三层同 P2）：
   - 检测到 regime 突变信号（环境变量 `INJECT_REGIME=1` 时工件含"历史证据整体失效"标记）→ trace `gate:INTERRUPT`，`interrupt("regime 突变/换基判断(不可逆, 等 D)")`
   - 有失败项且未触发停止 → 环转
   - 停止触发 → END-STOP/END-CAP
   - 否则 `gate:PASS`，END

**route**：FAIL→final-review，保险丝 ≥6 次。

## 3. 八场景验收（run.py）

**025-A 正常**：EVIDENCE_FILE 固定样例（3 主张均双源独立无矛盾）→ `gate:PASS`、产物 3 section、reworks=0。
**025-B 崩溃续跑**：同 A + `CHECKPOINT_KILL=1`（轮询 sqlite checkpoints ≥3 时 SIGKILL）→ 重启幂等、产物完整、PASS、ck_at_restart≥3。
**025-C 环转**：INJECT_CONTRADICTION=1（样例中主张 c1 的两个来源说法冲突，首轮 cross-check 给 contradiction 但 explanation 空）→ 首轮 `gate:FAIL`（items 含 c）→ 返工轮 LLM 补解释 → `gate:PASS`、reworks=1。
**025-D 中断**：INJECT_SINGLE_SOURCE=1（主张 c2 只有 1 个来源）→ `gate:INTERRUPT`、末态 `__interrupt__` 含 c2 id、非 END。

**045-A 正常**：CHAIN_FILE 固定样例（3 结论均有引用有风险）→ `gate:PASS`、产物 3 section、reworks=0。
**045-B 崩溃续跑**：同 A + CHECKPOINT_KILL=1 → 幂等、完整、PASS、ck_at_restart≥3。
**045-C 环转**：INJECT_DANGLING_REF=1（结论 k1 引用不存在的段落标记 "§9"）→ 首轮确定性核验丢弃该行 → `gate:FAIL`（items 含 a）→ 返工轮修正引用 → `gate:PASS`、reworks=1。
**045-D 中断**：INJECT_REGIME=1 → `gate:INTERRUPT`、末态含 regime 文本、非 END。

**判定标准**：`{scenario, pass: bool, trace: [...], artifacts: {file: section_count}, ck_at_restart?(B), reworks}`，写 result-p3.json。

## 4. 边界

- 不改 P2/phase2/phase1 任何文件。
- 不做跨阶段回退边（04.5 的 repair_stage 回 01/02 是 P5 组合图的事，本试点只做阶段内环）。
- 不联网（LLM 只走 8787）。
- 卡住时：根因写 RESULT.md 坑记录，限本目录内能修则修，修不动标 BLOCKED 继续其他场景。
- commit 只 add 本目录 + .gitignore，排除 output/ 和 *.sqlite*。
