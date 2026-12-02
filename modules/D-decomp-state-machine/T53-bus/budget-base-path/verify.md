# 04-verify: 预算控制实验基础路径 — 验证对照表

日期: 2026-11-29 · 验证对象: 阶段 1 落盘 (commit `972fd55c9`)
- `modules/B-pipeline-ablation/data/q9-budget-scan/analysis.json` (12/12 全覆盖)
- `modules/B-pipeline-ablation/data/q9-budget-scan/analysis-curves-20261128.json` (三轴曲线 + B* + 约束绑定 + 单调性)
- 口径标准: `tasks/B-pipeline-ablation/stage-ablation/budget-control-experiment-design-20261128.md` §4.1 三条件 + §4.2 次判决 + §4.5 caveat

## 检查项对照表

| # | 检查项 | 证据 (handle) | 通过否 |
|---|--------|---------------|--------|
| 1a | 三轴数字可从 analysis.json/curves 复算 — 档 100 抽验: cov_leaf/cov_gate/inst 档级均值 = per_run 均值 | 独立脚本 (不依赖 curves 脚本) 从 `analysis-curves-20261128.json` per_run 重算: 档100 cov_leaf=0.0317 cov_gate=0.0606 inst=0.1111, 与落盘 `curves["100"]` 逐项相等 (4 位小数) | ✅ |
| 1b | 同上 — 档 300 抽验 | 独立重算: 档300 cov_leaf=0.0476 cov_gate=0.0606 inst=0.2222, 与落盘 `curves["300"]` 逐项相等 | ✅ |
| 1c | inst 轴独立重算 (SIG 机械判分, 零 LLM) vs 落盘 | 12 run 全部: 独立 `q9_gold_signatures.SIG` 重算 == curves per_run.n_inst; 其中 10 run 另与已落盘探针 `formula-instantiation-probe-20261127.json` 一致 (300-r2/r3 为探针落盘后补判, 同 SIG 同口径) | ✅ |
| 1d | gate 矩阵交叉一致: curves per_run.confirmed_units ↔ analysis.json gate_matrix | 11 gate × 4 档 = 44 格全核: hits/3 (round 4) == gate_matrix 值 (唯一初判 mismatch 为 2/3=0.6667 浮点舍入, 按管线 round(,4) 口径一致) | ✅ |
| 1e | 12 个 run 原始文件未被修改 | `git status --short modules/B-pipeline-ablation/data/q9-budget-scan/` = clean (tracked run json 无 diff); 本任务只写 analysis.json / analysis-curves-20261128.json / 新脚本 | ✅ |
| 2a | 每 run stop_reason 齐全 (§3.4) | `analysis-curves-20261128.json` → `per_run[*].stop_reason`: 12/12 有值 (budget_cap×11, depth_ceiling×1 = 300-r1 realized 298/300 末节点 L4) | ✅ |
| 2b | 约束绑定档级分布 + 剔除规则判定 | `constraint_binding`: 50/100/150 各 3/3 budget_cap; 300 = 2/3 budget_cap + 1/3 depth_ceiling → n_non_budget_cap=1 < 2, **不触发 §3.4 剔除**, 300 档保留在单调性比较 (注记: 300-r1 受 depth 墙影响, 其 cov 读数可能略低于纯预算效应) | ✅ |
| 2c | §1.2 重锚纪律 (|realized−budget|/budget > 15%) | `constraint_binding[*].max_realized_dev`: 50/100/150 = 0.0, 300 = 0.0067 (298/300) → 全档未触发, x 轴 = budget 参数成立 | ✅ |
| 2d | 单调性口径 (§4.1 条件 1: rep 级 9 配对 ≥7 一致, 4 段中 ≥3 段) | `monotonicity_rep_level`: cov_leaf 段 50<100=9/9, 100<150=7/9, 150<300=7/9 → 3/3 段一致 (719 段缺, 见 3-719); inst 段 9/9, 7/9, 9/9 → 3/3 段一致 | ✅ |
| 3a | caveat 1 (rep 级优先于池化 CI) 是否影响本批判决 | 影响=已遵守: 判决全部走 rep 级方向一致性 (检查 2d), 未用池化 CI; 档级数字均标 n=3 | 携带, 不阻塞 |
| 3b | caveat 2 (judge 族: bge-m3 0.70 + 27b non-IRR; inst 零 LLM) 是否影响 | **影响显著**: 全档 sim_medians 0.583-0.600 全部 < 0.70 阈值 → cov 轴接近 0 可能是阈值伪影而非真零覆盖 (analysis.json threshold_diag verdict 明示「单档≈0 分不清阈值过高 vs 低预算真没覆盖」)。inst 轴零 LLM 不受此限 → 判决主信号取 inst, cov 作旁证 | 携带, 降级 cov 权重 |
| 3c | caveat 3 (题面 v0 风格, 非 v1) 是否影响 | 影响=已限域: 判决限「机制形状」(曲线斜率/拐点位置), 不报 cov 绝对值; 本批结论措辞遵守 | 携带, 不阻塞 |
| 3d | caveat 4 (719 档 soft cap 未跑满) 是否影响 | **不适用**: 719 档无真 run (D 11-27 15:50 停扫决策, 伪产物在 quarantine-20261127/, 本任务未触碰)。判决按 4 档 (50/100/150/300), 上界档不可测 → 写入效度注记: B* 只能判「≤50 或 [50,300] 内」, 不能判 300→719 段 | 携带, 限域 |
| 3e | caveat 5 (n=3 功效: 定位置不定强度) 是否影响 | 影响=已遵守: 判决措辞限「拐点位置在 X 档」, 不报「X 比 Y 好 δ」 | 携带, 不阻塞 |
| 3f | caveat 6 (搜索降级: verify 节点 degraded, 测的是分解覆盖非验证后覆盖) 是否影响 | 影响=已限域: 12 run 的 verify 节点 status=degraded (300-r1 末节点实证), cov 命中依赖 decompose 文本; 跨批 (有检索态) 对比须带此 caveat | 携带, 限域 |
| 4 | 719 缺失写进效度注记 (任务卡要求) | `analysis-curves-20261128.json` → `caveats[0]`: "719 档缺失 (D 11-27 15:50 停扫决策, 伪产物 quarantine-20261127/): 判决按 4 档, 上界档不可测 = 效度注记" | ✅ |
| 5 | 门禁: 数字复算一致 (1a-1d 汇总) | 档100/档300 三轴均值 + inst 12 run + gate 44 格, 全部一致 | ✅ |

## 判决输入汇总 (供 05-accept)

- **三轴曲线 (n=3 均值)**: cov_leaf 0.0 → 0.0317 → 0.0317 → 0.0476; inst 0.0317 → 0.1111 → 0.127 → 0.2222; cov_gate 0.0 → 0.0606 → 0.0606 → 0.0606
- **B\*** (θ_pareto=0.01/节点, 三轴): 均 = 50 (首段即塌, 全程斜率 < θ)
- **单调性**: cov_leaf 3/3 段一致, inst 3/3 段一致 (719 段缺)
- **无效判据**: cov 全档 < 0.10 触发 (最高档均值 0.0476; 12 run 中 7 个 = 0) → 按 §4.1 转 §4.3 诊断分支; 结合 caveat 3b (阈值伪影风险), 诊断方向 = COS_THRESHOLD 重标定 (analysis.json threshold_diag 已预置该 verdict)
- **条件 3 (主干-细节分离)**: 无档在拐点以下 (B*=50), 字面不可评; 观测: cov_trunk 全 12 run = 0, cov_detail 非零 5/12 → 若重标定后 cov 恢复, 「先砍主干」形态 (trunk 全 0) 与假说相反, 需重标定后重判
