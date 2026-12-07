# origin: ai
# agi-budget-paper 单元 · report（补写 2026-12-08，抽自 design.md claim 清单 C1-C6）

## 结论（每条带文件指针 + 置信度）
1. **C1 预算买体量不买质量**：coverage 轴随预算升但质量轴（可验证具体化）不升；
   G6 截断对照 300 截 6.6k→cov 0.667→0.476（=50 档）。→ `design.md` C1 行（conf 0.7）
2. **C2 长度伪影是判官特异**：同族 qwen 长度偏倚大，异族 gemini 截断对照 Δ=0
   （150 full=12 vs trunc=12）。→ `data/gap1-cross-judge-round1-20261203.md`（conf 0.7）
3. **C3 质量轴不可测（跨判官+跨 run 双重成立）**：run 方差 ≥ 判官间噪声 ≥ 预算档差；
   n=3：50 档 σ≈4.3、150 档两判官 σ≈2.7、pooled QWK=0.365(fair)。→ `design.md` C3（conf 0.8）
4. **C4 预算=成本旋钮非质量旋钮（meta-claim）**；推荐工作点 budget=300（成本效率拐点）。
   → `design.md` C4 + `report/_sec/06_analysis-cost-knob.tex`（conf 0.7）
5. **C5 OOD 判决**：域味该删、核 general、config 层净值负（S0_hw 0/37、S1_hw +5.4pp 出带）。
   → `design.md` C5（conf 0.7）
6. **C6 仪器发现**：Gemini 输入框 32000 字符硬上限，52k/47k prompt 均静默截断到 32000。
   → `design.md` C6（conf 0.8）

## 论文成品
- 顶会格式 ~8-10 页正文已写出并编译：`report/paper.tex` → `report/paper.pdf`（九节 `_sec/01..09`）。
- Related work 显式区分 Stackelberg 2606.23026（镜像命题"减 token 不掉质量"，无 gold 被动信号）。

## 诚实边界（写进 limitations）
- 单模型（qwen3.8-27b-mtp）+ 单 harness + 单题（Q9 GPU 硬件成本）为主，跨模型/跨题泛化未做。
- 判官一致性 fair 级（QWK 0.365）→ 任何跨判官绝对分数 claim 不成立，只 claim"噪声淹没信号"负结果。
- gold 树本身 AI 写，coverage 口径依赖 gold 单路径假设 [待核验]。
- 口径错位残留：coverage 只 claim 相对趋势（随预算升），不 claim 绝对值。

## 素材缺口
- C1/C4/C5 的 commit 锚点（4f62e35dc / c4f472803 / 7ac9382a5+a07f0c620）未逐 commit 复核，标 [待核验]。
