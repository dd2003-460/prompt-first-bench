# origin: ai
# sm-bench 单元 · report（结论每条带文件指针 + 置信度）

## 结论
1. **S5 > S1 > S0，memory hook +0.19**（S5 0.805 / S1 0.630 / S0 0.615，j=v3, n=15/臂）。
   → `reports/RESULTS-FINAL.md`、`reports/version-matrix-20261126.md`（conf 0.7，同族 judge，n=3/臂格子 CI 宽）
2. **recall 轴 scaffold 无增益、结构轴 0→100%**：bare ~70% vs graph ~61% 在方差内；
   graph 30/30 二级带交付物+验收（100% 可执行），bare 机器可解析 work-package 行 = 0。
   → `research/bare-vs-graph-20261201.md`（conf 0.7，run 间方差内，red team 已自检"奖励啰嗦"伪影）
3. **跨 judge 谱系偏移 +0.06~+0.18 = 仪器差非模型差**；canonical=j=v3；`j=final` 是误导名（实为 v1 产物）。
   → `reports/version-matrix-20261126.md`（conf 0.85，Lead 2026-11-26 逐位核验 scores-v3.json 与 RESCORE-V3-NOTES 吻合）
4. **预算 = 成本旋钮非质量旋钮**（Pareto 主线，K7 在跑 13/15）。
   → `reports/ROADMAP.md`（conf 0.6，扫描未完）
5. **DRB 对标 CellCog Max=56.72**，judge 绝对值未异源复核（T8-C3-v3 blocked：无非 Qwen 端点）→ 分数仅作同机横向比较。
   → `reports/s5-sm-bench-report.md` §0（conf 0.7，口径声明）

## 素材缺口
- DRB 各题实际出分：`reports/s5-sm-bench-report.md` 仍是骨架（"随 drb-1/2/16 出分逐题填充"），
  drb-1 首跑分未落盘 → 对标线是否达成**暂无数据**，未编。
- 预算-Pareto 拐点：K7 扫描未完（13/15），拐点数字暂无，未编。
