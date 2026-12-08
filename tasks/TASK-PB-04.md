# origin: ai · TASK-PB-04 问题评估报告（personal-decision-battery）
# 载体：sub-27b（本地文件，无网络）｜依赖：PB-01/02/03a/03b 全部完成｜产出：pfb/bench/personal/reports/
# 任务卡是唯一指令来源，不要读其他规划文件。

【执行前必读】
1. 本任务是 personal-decision-battery goal 的第 4 步：为 8 道个人决策题各出一份「问题评估报告」
2. 产出落盘 pfb/bench/personal/reports/personal-0N-{domain}-assessment.md（8 个文件）
3. 完成后 git add + commit（pfb 仓）
4. 截断风险对策：每完成 2 个域就增量写并 commit 一次

## 输入（只读）
- 题目：pfb/bench/questions/personal-0N-{domain}.txt（8 个）
- gold 分解树：pfb/bench/personal/gold/personal-0N/{tree.md,tree.json}（8 域）
- 条件信号：pfb/bench/personal/conditions.json（PB-01 产出，8 域现状+偏好+signal_strength）

## 报告内容（每域一份，≤50 行）

1. **题目可解性**：题面给定信息是否足以定出唯一最优解？欠定维度有哪些（对照 gold 树的 A# 假设节点逐个列）？每个欠定维度标：翻转条件（gold 树已写）+ 若 D 给定真实值后该维度是否改变 top1 结论（按 gold 树结构推断，标"推断"）
2. **数据依赖**：S-a 叶子（可查）列清单 + 查询路径；B 黑盒叶子列清单 + 测法。标哪些 S-a 值在 gold 里是"量级估计"（未联网核验）
3. **语料覆盖**：对照 conditions.json 该域 signal_strength（strong/weak/empty）——strong 域：gold 树哪些节点直接用了语料信号（溯源 C#）；empty 域：gold 树哪些节点是纯假设（A#），D 修正时优先看哪些
4. **问题质量评分**（1-5）：①口径清晰度（根节点公式是否无歧义）②候选空间完备性（gold 树候选分支是否覆盖合理选项）③可判分性（judge 能否机械判对，黑盒占比多少）④语料锚定度（personal 特色：条件是否真来自 D 本人）。每项 1-5 + 一句理由
5. **给 D 的修正清单**：按优先级列 3-5 条"D 只需回答这几个问题，gold 就能从初版升到终版"的具体问题（从 A# 假设节点里挑翻转影响最大的）

## 约束
- 不编造语料没有的信号；conditions.json 是 empty 的域，报告里明说"该域 gold 为纯假设骨架，待 D 修正"
- 评分必须对照 gold 树实际节点数（tree.json 机械数），不凭印象
- 8 域报告写完后，追加一份汇总 pfb/bench/personal/reports/_summary.md（≤30 行）：8 域评分矩阵 + 共性缺口 + D 修正优先级 top5

## 验收清单（自验后 commit）
- [ ] 8 个 assessment.md + 1 个 _summary.md 落盘
- [ ] 每个报告的"欠定维度"数量与 tree.json 的 leaf:A* 节点数一致（机械核）
- [ ] 每个报告 ≤50 行，_summary ≤30 行
- [ ] 无编造：empty 域报告不含任何"语料显示…"表述
- [ ] commit message: "personal-battery: PB-04 problem assessment reports (8 domains + summary, v0)"
