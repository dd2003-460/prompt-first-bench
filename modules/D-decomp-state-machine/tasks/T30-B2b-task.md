# T30-B2b 特例覆盖判据（证伪探针）

【执行前必读】
1. 本任务必须走 1-loop：先读 sop/arena-loop-pipeline.md + loop/prompt-first/00..04.5
2. 每阶段产出落盘 loop-artifacts/stages/<N>/
3. 完成后 commit + push
4. 通道故障 → 报告 Lead 降级，不得静默跳过

## 背景（自包含）

T30 建模报告完整性 goal（stage-gate goal_id=T30-modeling-report）。B2a 恒等判据实测 0/30
（commit 7b753a3af）：gold 与模型公式变量名零重合，代数恒等判不出。本任务建 B2b 特例判据：
**gold 公式是模型公式的特例吗**（模型代入特定参数后退化成 gold）——这是 D 定义的"覆盖或超出"。

**执行通道：Lead 本地**（需本地 sympy 1.14 + antlr4 4.11.1 + 实验数据；arena 无此环境，N/A）。

## 输入（路径）

- gold 10 真等式：`experiments/stage-ablation/oood-probe/t30-b2-gold-equations.json`（B1a 落盘，9/10 可解析）
- 模型树 r1/r2/r3：`experiments/stage-ablation/oood-probe/sm-realtask-defclosure-27b-r{1,2,3}.json`
- 归一化工具：`experiments/stage-ablation/oood-probe/analysis/t30-b2a-mvp-diff.py`（下标→单符号占位，复用其 normalize 函数）

## 任务（≤100 行写入）

1. 写 `analysis/t30-b2b-special-case.py`：
   - 变量映射表：gold var ↔ 模型 var。生成=LLM（本地 27b, temp 0.2, 只给 gold 等式+模型节点 claim 文本，输出 JSON 映射）；**人工抽核**：每 run 抽 3 对映射人工核对语义。
   - 特例判定：对每个 gold 等式 × 每个候选模型公式（候选=covered_map 映射目标 ∪ 同层节点）：模型公式中未被映射的变量视为自由参数，代入特例值（映射表给定）后与 gold 化简，残差=0 → 覆盖。
   - 输出 `t30-b2b-special-case.json`：10 gold × 3 run 覆盖矩阵 + 每对判定依据（映射/代入值/残差）。
2. fixture 自检（判据可靠性下界，B5a 内嵌）：
   - recall 下界：gold 自身 + 恒等映射 → 必须判覆盖（10/10）。
   - precision 下界：gold × 无关公式（取另一领域公式 5 条）→ 必须判不覆盖（0/5）。
   - 两 fixture 任一失败 → 判据不可用，停止，报告 Lead（不得硬凑）。

## 验收（机器可查）

- 覆盖矩阵 JSON 落盘 + commit。
- fixture 两下界全过（落盘 fixture 结果）。
- **证伪门**：3 run 覆盖数/10 全 <50% → 结论"27b 符号推导能力不足，B6 不接线"（有效结论），goal 走失败降级；≥50% → 继续 B3/B6。
- 独立性：映射生成 prompt 只含 gold 等式+模型 claim，不含 gold 之外的验收信息（grep 可查）。

## 失败降级

- 映射表 LLM 生成质量差（抽核 <2/3 对）→ 降级为纯人工映射（10 等式 × 少量候选，机械可承受）。
- sympy 特例代入搜索爆炸 → 限定候选集（covered_map 目标 ∪ 同父节点 ≤20 条），记录剪枝数。
