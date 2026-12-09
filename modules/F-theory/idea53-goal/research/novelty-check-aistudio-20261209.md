# origin: ai
# 查新：随机结构-树结构-公式目标函数-信息增益（#57+#68 组合 claim）
# 日期：2026-12-09 · 双源交叉：Google AI Studio (Gemini 4 + Grounding search) + 直接 arXiv API
# 原始 AI Studio 回复全文：/tmp/aistudio-novelty-raw.txt（16003 chars，含 35 条检索词）

## 方法
1. ego-browser 打开 aistudio.google.com/app（登录 yinxianggao1@gmail.com），Gemini 4 Hydrogen + Grounding with Google Search
2. 单条结构化查新问题：claim 组合 A/B/C/D 四项 + "A+B+C 组合是否出现"
3. 独立第二源：直接打 arXiv API（不经 Gemini），7 组关键词交叉验证 gap 判断
4. 全部 21 个 arXiv ID 经 arXiv API id_list 验真（标题+日期全对上，无幻觉引用）

## 结论（双源一致）

| 组件 | 状态 | 说明 |
|------|------|------|
| A: GPU/TCO 随机性能下的闭式 flip 阈值 | GAP | 最接近：Wattlytics(2604.08182) 用数值 MC/Sobol；Mélange(2404.14527) 确定性 ILP；ski-rental breakeven(ICAC 2013) 是确定性需求未知。无一用 log-normal 下 Φ 闭式 |
| B: 树组合目标的闭式可解性结构判据（结构×参数化联合） | GAP | 最接近：DGP(1812.04074, Boyd 系) 给 log-log 树规则但只认证确定性凸性供 CVXPY 数值解，不做不确定性传播；2607.25361(Zhou/Wang/Reps) 对 +/max/min 成本树算矩带误差界，用 prefix-tail 近似，不做 log-仿射/log-sum-exp/ridge 三级闭式分级，也不含参数化选择维度 |
| C: LLM 推导闭式公式（vs 数值求解）+ 机械数值 judge 的 benchmark | GAP（邻域拥挤） | 邻域1：HARDMath(2410.09988)/LLM-SRBench(2504.10415)/UTMath/ASyMOB(2505.23851) 有机械数值判分但域是纯数学/物理；邻域2：NL4Opt(2303.08233)/Mamo(2405.13144)/OptiBench(2407.09887)/OptMATH(2502.11102) 域是 OR 资源分配但判分靠数值 solver 或 LLM judge。无一覆盖"小本地模型 × 资源分配 × 闭式目标函数 × 机械数值 judge"四要素交集 |
| D: 信息增益/信息论目标用于硬件选择 | OCCUPIED | TrimTuner(2011.04726) Entropy Search、FlexiBO(2001.06588) 成本感知信息增益。D 作为独立卖点已死，只能作为 log-仿射 flip 边界上的解析实例化（该特化未见发表） |
| **A+B+C 精确组合** | **NOVEL / 未见发表** | 双源均无命中 |

## 直接 arXiv API 交叉（第二源，不经 Gemini）
- `all:"total cost of ownership" AND all:"closed-form"` → 0 命中
- `all:"GPU" AND all:"breakeven" AND all:"analytic"` → 0 命中
- `all:"expression tree" AND all:"uncertainty" AND all:"closed-form"` → 1 命中 VaSST(2602.23561, 符号回归变分推断，无关)
- `all:"closed-form" AND all:"benchmark" AND cat:cs.CL` → 8 命中全部无关（多标签/文化/语言基准）
- `all:"information gain" AND all:"hardware selection"` → 0 命中
- 与 Gemini 的 gap 判断一致

## 最危险对手逐一区分（摘要级核验）
1. **2607.25361 (Best of Times, Zhou/Wang/Reps 2026)**：量子中继/RFID/fork-join 成本树的矩计算，+、max、min 组合，bottom-up surrogate 分布（prefix 精确 + tail 参数拟合）。区别：①它算矩不做闭式可解性分级 ②无 log 空间仿射维度 ③无参数化选择维度 ④域是通信/分布式协议不是资源分配 ⑤无 LLM benchmark 成分
2. **DGP (1812.04074, Agrawal/Diamond/Boyd)**：log-log 变换下的树组合规则（monomial=log 仿射 / posynomial=log-sum-exp / GG=max of posynomials）——**它的三级结构和我们 tier 1/2/3 惊人同构**。区别：DGP 是给确定性优化的凸性认证（喂 CVXPY），不做随机扰动下闭式传播，不做参数化依赖的可解性，不做 LLM benchmark。我们必须在论文里显式引用并区分（否则审稿人第一个问这个）
3. **Wattlytics (2604.08182)**：GPU TCO 决策支持平台，数值不确定性传播。域重叠（GPU TCO）但方法完全不同（数值 vs 闭式）
4. **HARDMath/LLM-SRBench 系**：机械判分同构，域不同（纯数学 vs 资源分配）

## 风险与后续
- ⚠️ 本查新是单轮 AI Studio + 单轮 arXiv API，未做 arena 对抗核验（1-loop 02.5 标准是 ≥2 源，此处已满足 2 源但同源家族偏少）
- 论文必须引用并显式区分：DGP、2607.25361、Wattlytics、HARDMath、NL4Opt/OptiBench 系
- D 的信息增益卖点（D 项）单独不成立，只能作为 A 的解析特化
- 待办：arena 对抗核验一轮（找我们论证的漏洞）+ 上述 4 组最危险对手的全文精读（尤其 2607.25361 的方法节）
