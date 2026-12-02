# 任务卡: 预算控制实验基础路径（补评分 → 三轴曲线 → B* → 预注册判决）

> 唯一指令来源。设计文档: `tasks/B-pipeline-ablation/stage-ablation/budget-control-experiment-design-20261128.md`（§4 判决规则 / §5.1 基础路径 / §5.3 执行顺序）。
> 数据目录: `modules/B-pipeline-ablation/data/q9-budget-scan/`（12 真 run 在盘: 50/100/150/300 × 3 reps，文件名 `q9-<budget>-r<rep>-<ts>.json`）。
> **719 档不存在**（D 11-27 15:50 停扫决策，伪产物在 `quarantine-20261127/`）——不补跑、不碰隔离区、判决按 4 档做，719 缺失写进效度注记。

## 现状（已核，勿重查）
- `analysis.json` 已记分 8 run（50×3/100×3/150×2）。**未记分 4 run: 150-r3、300-r1、300-r2、300-r3**。
- 评分基建: `modules/B-pipeline-ablation/analyze_q9e_scan.py`（三轴管线）+ `modules/B-pipeline-ablation/research/q9_formula_instantiation_probe.py`（inst 轴结构）。
- cov 轴 = bge-m3 embedding 匹配（本地 CPU，无 LLM 调用）；inst 轴 = 机械秒级；gate 同管线。**全程零 8787 调用**。

## 阶段 1 · 03-exec（执行改动）
1. 补评分 4 run: 复用 analyze_q9e_scan.py 管线（先读懂其入口与输出格式，再决定是改调用参数还是写薄 wrapper——能复用不重写）。
2. 更新 `analysis.json`: 12/12 run 全覆盖（n_runs_per_budget 50/100/150/300 各 3）。
3. 三轴曲线（cov/inst/gate × 4 档）+ B* 计算（设计文档 §4.1 定义的拐点判据），落盘 `analysis-curves-20261128.json`（脚本生成，不手抄）。
4. 每步 commit（git add 只加本任务产生的文件，**不 push**）。
- 门禁: py_compile/json 可解析；analysis.json 12/12；每改动项有 commit。

## 阶段 2 · 04-verify（验证）
对照设计文档 §4.1 三条件 + §4.2 次判决，逐条核:
1. 三轴数字可从 analysis.json 复算（抽 2 个档重算比对）。
2. 判决所需口径齐全: 每 run stop_reason/约束绑定（§3.4 要求，非 budget_cap 档从单调性比较剔除并注记）。
3. 效度 caveat 6 条（§4.5）逐条标注是否影响本批判决。
落盘 `verify.md`（对照表: 检查项 | 证据 | 通过否）。commit。
- 门禁: verify.md 全项有证据 handle；数字复算一致。

## 阶段 3 · 05-accept（判决落盘）
1. 按 §4.1 判主判决（证伪/证实"预算控制成立"），§4.2 判 150 vs 300。
2. 设计文档追加「判决执行记录」节: 判决结论 + 三轴曲线摘要 + B* + 效度注记（含 719 缺失）+ commit 链。
3. 写 `accept.md`（验收对照 + 最终 commit 列表）。commit。
- **不 push。不补跑任何 run。不碰 quarantine-20261127/。不修改 12 个 run 原始文件。**
- 卡住 >2 轮 → 写 `modules/D-decomp-state-machine/T53-bus/budget-base-path/cc-to-lead.md` 说明卡点，不要硬猜。
