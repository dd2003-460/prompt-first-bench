# origin: ai
# sm-bench 单元 · data（登记 module 级原位文件，登记代替搬迁）
# 注意：scripts/ 内脚本对这些路径多为硬编码引用，**不要移动**；此处仅登记归属。

## 核心脚本（module 级 scripts/，原位不动）
| 文件 | 角色 |
|---|---|
| `scripts/s5_pipeline.py` | S5 主管线（1325 行） |
| `scripts/s5_state_machine.py` | 状态机主体（1854 行，全局 _nid 计数器修 id 撞号） |
| `scripts/langgraph-pfb-full.py` | 模块化 LangGraph 版（617 行） |
| `scripts/ablation_stats.py` | 04-verify 统计管线（(qid,arm) 分组、CI、缺口对账） |

## 数据/产物（原位）
| 文件 | 角色 |
|---|---|
| `data/*.json`（runs-s5-sm-*、runs-langgraph-pfb-*、sm-gpu-formula-resume-ckpt.json 等） | SM 各题 run 产物（原位登记，含 checkpoint 断点） |
| `data/J-drb-2-reverified.json`、`data/J-gpu.json` | judge 结果 |
| `reports/s5-sm-bench-report.md` | DRB pilot 报告骨架（口径+收敛判据） |
| `reports/RESULTS-FINAL.md` | V3 judge 主结果（61 runs） |
| `reports/G5-five-arm-comparison.md` | 五臂对比验收交付 |
| `reports/version-matrix-20261126.md` | arm×qid 消融矩阵 + canonical judge 声明 |
| `reports/scoring-v2.md` | v2 评分（90 runs，H1/H2/H3 检验） |
| `reports/ROADMAP.md` | 实验路线图（预算-Pareto 主线） |
| `research/s5-pipeline-spec.md` | 节点/转移规格 |
| `research/sm-bench-framework-selection.md` | deepresearch 对照组框架选型 |
| `research/state-machine-survey.md` / `state-machine-comparison.md` | 状态机选型调研 / PFB vs LG 对比 |
| `research/bare-vs-graph-20261201.md` | 裸 27b vs graph01 两轴对照 |
