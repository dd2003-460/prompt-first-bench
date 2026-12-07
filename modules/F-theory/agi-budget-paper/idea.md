# origin: ai
# agi-budget-paper 单元 · idea（补写 2026-12-08，抽自 design.md claim 清单 + report/paper.tex 标题/引言头部）

## 命题（论文 thesis，collision-check 后收窄，conf 0.6）
在预算可控的研究 agent 里，**计算预算是成本旋钮（买体量/覆盖），不是质量旋钮（不买可验证质量）**。
机制：预算增加 → 文本变长 → 同族判官长度偏倚 + 异族判官 ≥32k 低分 → 质量轴在本 harness 下不可测
（噪声淹没信号）。
差异化（vs Stackelberg 2606.23026 镜像命题"减 token 不掉质量"）：本工作有 gold 标准 +
截断因果对照 + 机制解释；对方是无 gold 被动信号。
（来源：design.md 一句话 thesis 节；论文标题 = "Budget Scaling in Research Agents Is a
Measurement Problem: Length, Selection, and Judge Architecture Interact to Produce Apparent Quality Trends"）

## 可证伪预言（= design.md claim 清单 C1-C6，逐条带反证条件）
1. **C1 预算买体量不买质量**：coverage 轴随预算升，质量轴（可验证具体化）不升。
   反证：某预算档质量轴显著高于低档且截断对照不翻转。
2. **C2 长度伪影是判官特异**：同族(qwen)长度偏倚大，异族(gemini)截断对照 Δ=0。
   反证：异族判官也呈现同等长度偏倚。
3. **C3 质量轴不可测=双重成立**：run 方差 ≥ 判官间噪声 ≥ 预算档差
   （n=3：50 档 σ≈4.3、150 档两判官 σ≈2.7、pooled QWK=0.365 fair）。
   反证：增大 n 后预算档差跑出 CI。
4. **C4 meta-claim**：预算=成本旋钮非质量旋钮（跨程序）；推荐工作点 budget=300（成本效率拐点）。
5. **C5 OOD 判决**：域味该删、核 general、config 层净值负（S0_hw 0/37、S1_hw +5.4pp 出带）。
6. **C6 仪器发现**：Gemini 输入框 32000 字符硬上限，判官对文本完整性/长度敏感
   （52k/47k prompt 均静默截断到 32000）。

## 置信度
thesis conf 0.6（collision-check 后收窄；C1-C6 各带 conf 0.6-0.8，见 design.md 溯源表）。
⚠️ n=3/档 是小样本，C3 的"不可测"结论本身依赖 run 方差估计。
