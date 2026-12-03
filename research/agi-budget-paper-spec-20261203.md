# origin: ai · 2026-12-03 · AGI-budget 论文收口 spec（骨架 + claim 清单 + 数据溯源）

> 战略拐点（decomposition L315）：主线执行阶段完成，无干净 top-1 能力实验（均卡"载体题未构造+性价比未判"，D 12-03 判"再开能力实验=漂移"）。
> 下一步 = 收口成论文，检验是否达 D 2026-11-23 定的"顶会里程碑"。本 spec 是派 sub 写全文前的方向判断（Lead 职责），不是执行。

## 一句话 thesis（novelty 定位, conf 0.6, collision-check 后收窄）

**在预算可控的研究 agent 里，计算预算是成本旋钮（买体量/覆盖），不是质量旋钮（不买可验证质量）。**
- 机制：预算增加 → 文本变长 → 同族判官长度偏倚 + 异族判官 ≥32k 低分 → 质量轴在本 harness 下不可测（噪声淹没信号）。
- 差异化（vs Stackelberg 2606.23026 镜像命题"减 token 不掉质量"）：我们有 gold 标准 + 截断因果对照 + 机制解释；Stackelberg 是无 gold 被动信号。related work 必须显式区分引用。

## 可发表 claim 清单（每条带数据溯源, 全部本地已落盘）

| # | claim | 证据文件 | conf |
|---|---|---|---|
| C1 | 预算买体量不买质量：coverage 轴随预算升但质量轴（可验证具体化）不升 | ④b inst-v2 结案 4f62e35dc + G6 截断对照（300截6.6k→cov 0.667→0.476=50档） | 0.7 |
| C2 | 长度伪影是判官特异：同族(qwen)长度偏倚大, 异族(gemini)截断对照 Δ=0 | gap1-cross-judge-round1-20261203.md（gemini 150 full=12 vs trunc=12） | 0.7 |
| C3 | 质量轴不可测 = 跨判官+跨 run 双重成立：run 方差 ≥ 判官间噪声 ≥ 预算档差 | 本轮 n=3：50档 σ≈4.3, 150档两判官 σ≈2.7, pooled QWK=0.365(fair) | 0.8 |
| C4 | 预算=成本旋钮非质量旋钮（meta-claim, 跨程序）；推荐工作点 budget=300 | E-SYNTH 后记 c4f472803 + budget=300 成本效率拐点 | 0.7 |
| C5 | OOD 判决：域味该删, 核 general, config 层净值负（S0_hw 0/37, S1_hw +5.4pp 出带） | K4b 判决 7ac9382a5+a07f0c620 | 0.7 |
| C6 | 仪器发现：Gemini 输入框 32000 字符硬上限, 判官对文本完整性/长度敏感 | 本轮 52k/47k prompt 均静默截断到 32000 | 0.8 |

**诚实边界（必须写进 limitations）**：
- 单模型（qwen3.8-27b-mtp）+ 单 harness + 单题（Q9 GPU 硬件成本）为主，跨模型/跨题泛化未做 → future work。
- 判官一致性 fair 级（QWK 0.365）意味着任何跨判官绝对分数 claim 都不成立，我们只 claim"噪声淹没信号"这一负结果。
- gold 树本身是 AI 写的，coverage 口径依赖 gold 单路径假设 [待核验]。
- **口径错位残留（12-03 前提质疑登记）**：gold 标注停在公式层，系统输出系统性停在设计框架层；OOD 探针部分消化（三臂 numunit 密度高 13.2/11.2/5.2 per 1k，真缺口=source 标注近零），但 coverage 绝对值仍有口径风险 → 论文只 claim coverage 轴的**相对趋势**（随预算升），不 claim 绝对值。

## 论文结构（顶会格式, ~8-10 页正文）

1. **Intro**：研究 agent 的预算分配问题；"更多算力=更好研究"的直觉假设；我们的反直觉发现（预算是成本旋钮）。
2. **Setup**：harness（预算可控的 decomp 研究循环）、gold 标准、判官协议（同族/异族）。
3. **Experiment 1（C1）**：预算扫描 50/150/300，coverage 轴 vs 质量轴分离。
4. **Experiment 2（C2+C6）**：长度伪影的判官特异性 + 截断因果对照 + 32k 仪器上限。
5. **Experiment 3（C3）**：噪声分解（run 方差 vs 判官间 vs 预算档差），QWK 一致性。
6. **Analysis（C4）**：成本旋钮 meta-claim + 推荐工作点。
7. **Related Work**：Stackelberg 2606.23026（镜像命题, 显式区分）、length-controlled AlpacaEval、LLM-judge 长度偏倚文献。
8. **Limitations**：单模型/单题/单 harness、fair 级判官一致性、gold 自指。
9. **Conclusion**：预算可控研究 agent 的设计启示（别用预算买质量, 用预算买覆盖+外部核验）。

## 数据溯源（全部本地, sub 可直接读, 无需联网）

- 预算扫描 run：`modules/B-pipeline-ablation/data/q9-budget-scan/q9-{50,150,300}-r{1,2,3}-*.json`
- 判官分数：`modules/D-decomp-state-machine/T53-bus/budget-inst-v2/web-llm/g5-{chatgpt,gemini}-q9-*.json`
- 判官 prompt：同目录 `g5-prompt-q9-*.txt`
- 结果汇总：`research/gap1-cross-judge-round1-20261203.md`（本轮 n=3 全表 + QWK）
- collision 定位：`research/collision-check-thesis-20261203.md`
- ④b 结案：见 decomposition L315 附近 + ACCEPTANCE-NOTES.md
- OOD 判决：pfb-thinkmech/tasks/oood-general-probe/

## 派 sub 前的 Lead 判断（派发前三问）

1. **工具-域兼容性**：写论文是文本综合, 27b sub 能做（不需数值计算, 只需读本地 md/json 综合成 tex）。✓
2. **地基一手事实**：上面 6 条 claim 的数据溯源已全部列到文件级, sub 按 spec 读即可, 不需自己找。✓
3. **仪器效度**：论文本身是"测量仪器"的综合, 不涉及新测量。✓
4. **载体**：sub-27b（读本地 md/json → 写 tex, 无网络需求）。分节增量写 + 即 commit（防输出上限, qwen 大读大写教训）。
5. **新战线合法性**：论文收口是 decomposition L315 战略拐点的 top-1（不是新造战线）, 过 D 11-23 里程碑关 + 性价比关（素材已齐, 边际成本=综合, 产投比正）。✓

**下一步**：派 sub 按本 spec 写论文全文（分节, 每节 commit）。sub 无网络, 全部数据本地。
