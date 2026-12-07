# origin: ai
# sm-bench 单元 · design（控制变量矩阵 + 操作化）

## 控制变量矩阵
| 维度 | 取值 | 备注 |
|---|---|---|
| 臂 arm | S0 裸 / S1 分解树 / S5 全流程(memory hook) / S7F+S7V(hook+两遍核验) / S8G(通用质量规则) | reports/G5-five-arm-comparison.md |
| 题 qid | Q1-Q5, Q8, Q9 | 每题独立 gold |
| judge | v1(截断) / v2(gold_type) / v3(完整 gold, **canonical**) / Arena / D1 | 跨 judge_tag 不可比（version-matrix 解读规则） |
| 预算档 | 50/100/150/300 节点 | Pareto 扫描（ROADMAP 主实验 K7） |
| 统计 | bootstrap 95% CI(10k, seed=42) + paired sign test；n<8 禁方向标签 | ablation_stats.py 口径 |

## 操作化
- **状态机**：`scripts/s5_pipeline.py`(1325行) + `s5_state_machine.py`(1854行) + `langgraph-pfb-full.py`(617行模块化)。
  节点链：probe→decompose_l1→decompose→verify→rework→contradictions→checkpoint(S_α 停止判定)→stop
  （research/s5-pipeline-spec.md）。
- **六维指标** M1 事实/M2 结构/M3 hedge/M4 完备/M5 锚定/M6 溯源，权重 M1=0.35,M4=0.25,M6=0.15,M2=M3=0.10,M5=0.05（Q5 覆盖 M1=0.40）。
- **DRB 对标线**：CellCog Max=56.72；四维 judge 逐题权重不同（criteria.jsonl）；
  收敛判据=达标停（≥3 题 ≥56.72）或弱项穷尽停（连续 2 轮 <2 分且弱项集不变）（reports/s5-sm-bench-report.md §0/§1）。
- **同族 judge 纪律**：qwen 评 qwen 输出，绝对值只作同机横向比较。
