# origin: ai
# SV-2: stochastic GP 经典三篇精确定理提取（2026-12-09）
# 来源: Gemini 4 (gemini-4-hydrogen) + Google Search grounding, ego-browser AI Studio
# 原始输出: sv2-gemini-stochastic-gp-classics-raw-20261209.txt

## 关键结论（positioning 用）

### 1. Stark 1977 (JOTA 23, 167-187, DOI 10.1007/BF00932305) — paywalled
- **主定理是渐近的，不是精确的**：Mellin 变换 + 乘法 CLT，证明一般正分布系数下 Z* **逼近** lognormal，随机参数越多越接近。
- 摘要原句（verbatim）: "prove that the probability distribution of Z* approximates the lognormal distribution, independent of the distribution of the parameters"
- lognormal 系数下的精确性是其框架的平凡特例，不是主定理。

### 2. Ellner & Stark 1980 (NRLQ 27(4), 549-571, DOI 10.1002/nav.3800270404) — paywalled
- **扩展到 Δ>0**（Dupačová 2010 p.377 明确引 [9] 为此）。lognormal 成本系数，primal superconsistent+soluble，dual 唯一正最优。
- 引用 Rotar' 1970（多维 CLT 收敛速度）→ 是渐近/矩方法，**不是初等闭式**。

### 3. Dupačová 2010 (Kybernetika 46(3), 374-386) — OPEN ACCESS
- **最干净的 Δ=0 精确性表述（verbatim, p.376-377）**:
  "For Δ=0 ... there is a unique solution ... If this solution δᵢ≥0 ∀ᵢ then it is the optimal solution of the dual problem and it is possible to get an explicit representation of the optimal value function ... in terms of the coefficients cᵢ ... the logarithm of the optimal value function in (3) is an affine linear function in log cᵢ, hence, a lognormal distribution of cᵢ yields a lognormal distribution of the optimal value."
- §5 灵敏度分析: β 渐近正态 → 最优解/最优值渐近正态（Eq 18/19，delta 法，局部一阶）。
- 注意: 她得到的是 φ(β*) 渐近**正态**（非 lognormal），大样本一阶。

### 4. Δ=0 + lognormal ⇒ log(v*)~N 精确 的最干净引用链
- **Duffin, Peterson & Zener (1967)** (Wiley 教科书): 确定性 Δ=0 对偶公式 v*(c)=∏(cᵢ/δᵢ*)^(δᵢ*)，δ* 与 c 无关 ⇒ log v* 精确仿射于 log c。
- **Dupačová 2010** (open access) 作现代陈述 + **Stark 1977** 作问题引入（注意不要误标 Stark 为"证明 lognormal 下精确"）。

### 5. Δ>0 的分布结果全景（四类，非"只有 MC"）
1. Ellner-Stark 1980: 矩/分布渐近分析（paywalled，细节不可得）
2. Dupačová 2010 / Dupačová-Charamza-Mádl 1995: 灵敏度+delta 渐近正态（任意 Δ≥0，NLP 正则条件）
3. Avriel & Wilde 1970 / Wiebking 1977: E[v*] 上下界 + 一阶误差传播
4. MC/重复求解 + 鲁棒/chance-constrained 重构（Hsiung-Kim-Boyd 2008; Liu-Lisser-Chen 2016）

## 对我们 positioning 的含义（Lead 判断）

**对象区分是关键防线**：GP 文献研究的是**最优值 v*(c) 的分布**（c 随机，v* 是优化问题的解）；我们研究的是**固定表达式树 f(params) 在参数 lognormal 下的分布**（f 是 TCO 目标函数，不是优化解）。
- 他们的 Δ=0 精确性 ⇔ 我们的 tier1 log 仿射（δ* 与 c 无关 ⇔ 树系数确定）——**同构但对象不同**。
- 我们的 claim 必须表述为：表达式树层面（非优化层面）的精确性路由，GP 文献的 Δ=0 结果是其在优化语境下的对应物。
- 不能写"我们发现 Δ=0 精确性"（1967 就有），要写"我们把表达式树按 log 仿射性路由到 exact/asymptotic/MC，GP 文献（Duffin 1967, Stark 1977, Ellner-Stark 1980, Dupačová 2010）是其在优化语境下的对应物"。

## 核验状态（Lead 独立核验 2026-12-09）
- [x] Dupačová 2010 原文 verbatim 引述 ✅ 已独立核对（DML-CZ 全文 dml.cz/bitstream/handle/10338.dmlcz/140753/Kybernetika_46-2010-3_3.pdf + karlin.mff.cuni.cz/~kopa/papers/KYBER_MMEI.pdf）：核心句与 Gemini 引述逐字一致（§3, p.377）；Eq.(18)/(19) 渐近正态表述一致。注：Gemini 引述里夹带的"unique solution of the system ∑δᵢ=1"从句未在检索片段中出现（可能在省略段），论文引用时只用已核验的核心句。
- [ ] Stark 1977 / Ellner-Stark 1980 paywalled，只能靠 abstract + Dupačová 二手引用——positioning 措辞已按此保守化（不引用其内部定理细节）
- [ ] Avriel & Wilde 1970 的 E[v*] 界与我们 tier2 二阶 delta 的关系（是否同一阶）
