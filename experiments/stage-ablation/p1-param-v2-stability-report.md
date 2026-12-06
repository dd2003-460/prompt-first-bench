# P1 参数化 prompt v2 · 跨轮稳定性报告

# origin: ai

- 日期: 2026-12-06
- 同题同 prompt 4 轮（round1 为既有基线，round2/3/4 本轮新跑）
- 模型: qwen3.8-27b-mtp @ 127.0.0.1:8787（vLLM NVFP4），temperature=0.7, max_tokens=8000, enable_thinking=False
- prompt: `projects/AI-计算科学/D1-persona-align/tasks/understanding-d/prompts/P1_decompose_param.md`
- 题目: `runs-s5-sm-l4-disambig.json` 的 question 字段（本地工作站推理 Qwen3-27B 选型论证）
- 字面量判据: `p1-param-v2-check.py::extract_literals`（NUM_RE/UNIT/年份/版本号过滤 + 型号白名单剔除 + 节点引用号剔除），4 轮同一判据
- 解析: 3 轮均首次尝试（temp=0.7）解析成功，未触发 temp=0.3 重试

## 4 轮汇总

| 轮 | 节点数 | 含字面量节点数 | 字面量率 | 字面量总次数 | 变量表条目数 |
|----|--------|----------------|----------|--------------|--------------|
| round1 | 26 | 7  | 26.9% | 10 | 39 |
| round2 | 30 | 13 | 43.3% | 31 | 46 |
| round3 | 19 | 8  | 42.1% | 14 | 22 |
| round4 | 23 | 11 | 47.8% | 26 | 32 |

## 跨轮统计（4 轮）

| 指标 | min | max | mean | std (总体) |
|------|-----|-----|------|------------|
| 节点数 | 19 | 30 | 24.5 | 4.03 |
| 字面量率 | 26.9% | 47.8% | 40.0% | 7.9pp |

- 节点数极差 11（19↔30），CV ≈ 16%
- 字面量率极差 20.9pp（26.9%↔47.8%）
- 字面量总次数 10→31→14→26，无单调趋势，逐轮波动
- 变量表条目数 22–46，与节点数同向波动（分解越细变量越多）

## 结论：参数化效果跨轮不稳定

1. **字面量率跨轮波动大**：均值 40.0%、std 7.9pp，4 轮中 3 轮（round2/3/4）字面量率在 42–48% 区间，明显高于 round1 的 26.9%。round1 的"26.9%"是单次采样，不代表 prompt 的典型表现——按 4 轮均值，参数化 prompt 下仍有约 4 成节点携带字面量。
2. **节点数跨轮波动同样显著**（19–30，std≈4）：分解粒度本身不稳定，字面量率的分母也在漂移，进一步放大率的波动。
3. **解读**：prompt 的铁律约束（数值进变量表、claim 用符号）没有被稳定执行。模型在 temp=0.7 下对"哪些数值该参数化"的判断逐轮漂移——尤其硬件规格类数值（24GB/32GB/300GB 等）反复漏进 claim。参数化效果不能由单轮结果背书，后续评估需多轮均值口径。
4. **局限**：n=4，std 估计粗糙；round1 与 round2-4 由不同脚本执行（逻辑相同：同 prompt/同参数/同判据，仅输出文件名不同），判据一致性已用 round1 复跑校验（复算结果与原 check-result 完全一致：26/7/10/39）。

## 产物清单

| 文件 | 内容 |
|------|------|
| `p1-param-v2-stability-run.py` | 3 轮 driver（复用 run.py 逻辑，参数化轮号） |
| `p1-param-v2-stability-check.py` | 字面量统计参数化入口（复用 check.py 判据） |
| `p1-param-v2-round{2,3,4}-raw.txt` | 原始输出 |
| `p1-param-v2-round{2,3,4}-raw.parsed.json` | 解析后 {variables, nodes} |
| `p1-param-v2-round{1..4}-check-result.json` | 每轮字面量统计 |
| `p1-param-v2-stability-run.log` | 3 轮 run 日志 |
| `p1-param-v2-stability-report.md` | 本报告 |
