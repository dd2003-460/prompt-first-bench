# origin: ai · 2026-12-09 · Arena 交叉核验回执（仿射/加性难度轴）

## 元数据

- **会话**: affine-axis-crosscheck-20261209 (taskSpace, arena.ai/agent, 无仓库绑定)
- **任务卡**: `pfb/modules/F-theory/idea53-goal/research/arena-affine-axis-crosscheck-20261209.md`（指纹 496ce44cb78f5b7d，canonical 五维 PASS）
- **对象**: Gemini 4 Hydrogen（AI Studio, Grounding ON）关于"结构×参数化 2D 轴"的 5 条结论（原文 `/tmp/affine-gemini-raw-20261209.txt`）
- **耗时**: 10m16s · 交付 2026-12-09 23:03 CST
- **raw 全文**: `/tmp/affine-arena-answer-20261209.txt`（102373 字符含思考流）

## 核验结论（arena 判定，conf 为 arena 自评）

| 项 | 判定 | conf |
|---|---|---|
| A1 谱系 ⊂ 链 | **范畴错误**：仿射/log-affine/reciprocal-affine 定义在不同坐标系，同一空间两两不可比；posynomial log-凸 vs Roofline log-凹，凸性相反不成链。但"加性⊋仿射"严格成立（ax+by+c=(ax)+(by+c)；x²+y² 属加性不属仿射） | 0.9 |
| A2 60-80%/~100% | **无依据**：文法/词表/分布/判定标准四者未冻结，原则上不可测量；"无单一坐标映射线性化"对几乎一切非平凡树成立=零区分度。正确做法：冻结文法+词表→机械判定器→随机树+真实公式分层抽样→报比例+CI→与 LLM 通过率做相关性检验（参照 SRBench arXiv:2107.14351） | 0.9 |
| A3 KA 定理 | 方向对细节错：精确陈述 f=Σ_{q=1}^{2n+1}Φ_q(Σψ_{q,p}(x_p))，深度 2 宽 2n+1，内层函数固定且不可光滑（KAN arXiv:2404.19756）→ KA 对初等变换族版本不适用，恰证明限词表后轴有区分度 | 0.85 |
| A4 已发表框架 | **未找到完全对应**（负结论，多轮搜索）：轴2 最近邻=intrinsically linear（Kutner ch13）/ACE（Breiman-Friedman 1985）/Box-Cox/DGP；轴1=Griewank-Toint 部分可分/GP 结构类/GAM。无人组合成"坐标依赖可仿射性"分类体系 | 0.5 |
| A5 可机械化创新 | 受限类（有理函数+整数幂）全可判定：加性可分⟺混合偏导≡0；T 后仿射⟺二阶偏导≡0；posynomial⟺正系数单项式和——多项式恒等式测试（Schwartz-Zippel，SymPy 现成），O(n·|V|·poly)。任意初等函数时零等价不可判定（Richardson 1968）→ 必须限文法。结构分解 f=g∘h 多项式算法（Kozen-Landau 1989） | 0.8 |
| B1 撞车 | **部分撞车**：未发现"坐标变换→可仿射性作为 LLM benchmark 难度轴"直接工作，但 **ConvexBench（arXiv:2602.01075, 2026-02）几乎同构**（随机组合表达式树+机械化 DCP 凸性标签+深度难度轴+LLM 评测）。空位仍在：性质=affinability、轴=耦合/冲突、域=GPU 成本公式树。论文必须引用并差异定位 | 0.5 |
| B2 vs 几何规划 | GP monomial/posynomial 判定已是机械化标准流程（Boyd tutorial DOI 10.1007/s11081-007-9001-7；CVXPY DGP arXiv:1812.04074）。我们的增量四格：①无逐子树变换 profile ②反向约束重排闭包可解性无现成判定器 ③min 拆双约束+离散 SKU 难度分级不存在 ④与 LLM 难度相关性零测量 | 0.9 |

## 最重的纠错（推翻 Gemini 旗舰叙事）

Gemini 的旗舰例树（预算和+Amdahl+Roofline+吞吐）逐条代数重排后**全部是 GP 原生约束**（Σp·N≤B posynomial≤monomial；Amdahl s/N+(1-s)≤D；吞吐反向约束翻正；Roofline min 拆双约束 π≥R∧βI≥R），离散 SKU 外层枚举即可 → "接近 100% 不可约耦合→难"被其自己的例子推翻。**"不可一次性线性化" ≠ "不可解"**。

## 创新 top-3（arena 建议）

1. **Affinability Profile**：逐子树最小变换管道的机械判定器（SymPy+CVXPY+gpkit，1-2 人周）+ 首个实测分布（替换 Gemini 拍脑袋数字）
2. **重排闭包后的 GP/LLCP 可解性判定器** + 变换冲突定位（纠正"不可线性化=难"的错误叙事）
3. **ConvexBench 式 benchmark 换轴**：性质=可仿射性×耦合，域=GPU 成本公式树

## 根基假设警示（arena 五维③）

"结构×参数化轴能预测 LLM 通过率"目前**相关性实测为零**。arena 建议：先跑相关性实验（~1k 棵 GPU 公式树，测 LLM 通过率沿轴斜率）。有斜率→benchmark 论文（与 ConvexBench 差异定位）；无斜率→度量论文（首个实测分布）。两条路都不依赖 Gemini 谱系链成立。

## 关键引用（arena 提供，带 URL 验真）

- ConvexBench: arXiv:2602.01075（2026-02，最近撞车）
- HiBench: arXiv:2503.00912 / KDD'25 DOI 10.1145/3711896.3737378
- GSM-AB: arXiv:2611.27203
- KAN: arXiv:2404.19756；Practitioner's Guide arXiv:2510.25781
- DGP: arXiv:1812.04074 + cvxpy.org/tutorial/dgp
- Boyd GP tutorial: DOI 10.1007/s11081-007-9001-7, stanford.edu/~boyd/papers/pdf/gp_tutorial.pdf
- SRBench: arXiv:2107.14351；AI Feynman: arXiv:1905.11481
- Richardson 1968: DOI 10.2307/2271358；Kozen-Landau 1989: DOI 10.1016/S0747-7171(89)80027-6
- Box-Cox 1964: DOI 10.1111/j.2517-6161.1964.tb00553.x；GAM 1986: DOI 10.1214/ss/1177013604

## 待办（未派发，等 D 裁决）

- [ ] 创新点登记 IDEA-INDEX（affinability profile 判定器 = #68 第二维的机械化展开）
- [ ] 相关性实验（轴↔LLM 通过率）是否立项——11-23 红线：主线顶会里程碑前不开新实验
- [ ] ConvexBench 全文精读（撞车定位的第一手材料）
