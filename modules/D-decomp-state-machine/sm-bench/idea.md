# origin: ai
# sm-bench 单元 · idea（状态机核心 + S5 benchmark + 论文线）
# 抽取自 module 级 research/+reports/ 文件头部（2026-12-08 补写，前序 sub 计划定稿）

## 命题
结构化分解状态机（S5 SM：LangGraph 带环图 + sqlite checkpoint + 逐层分解/校验/返工）
在同族 judge 下优于无结构基线；其价值在**结构与可执行性轴**，不在 recall 轴。
（来源：reports/RESULTS-FINAL.md、reports/version-matrix-20261126.md、research/bare-vs-graph-20261201.md 头部）

## 可证伪预言
1. **S5 > S1 > S0**：memory hook 使总分 +0.19 左右（S5 0.805 vs S1 0.630 vs S0 0.615，j=v3）。
   反证条件：同 judge_tag 下 S5-S1 差落入 bootstrap CI 交叠区。
2. **预算 = 成本旋钮非质量旋钮**：预算升 → 覆盖/体量升，可验证质量轴不升。
   反证条件：某预算档质量轴（金标叶子覆盖）显著高于低档且 run 方差内稳健。
3. **脚手架不抬 recall 天花板**：bare 27b 与 graph 的 recall 差在 run 间方差内（~5pp）；
   结构轴 graph 100% 可执行 vs bare 0（机器可解析 work-package 行）。
   反证条件：n≥9 后 recall 差显著，或 bare 产物出现可解析结构。
4. **跨 judge 分数差 = 仪器差**：v1→v3 谱系系统偏移 +0.06~+0.18，同族 judge 绝对值仅相对有效。
   反证条件：异族 judge 复算后谱系偏移消失。

## 置信度
命题 conf 0.7（同族 judge 单源，绝对值未异源复核——reports/s5-sm-bench-report.md §0 明示）。
