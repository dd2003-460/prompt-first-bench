# general 解析框架方向 · 最终总裁决（2026-12-09）

> origin: ai（Lead 综合）。输入：
> 1. `general-framework-survey-20261209.md`（arena 4 路调研，259 行，含具体数学）
> 2. `general-framework-local-20261209.md`（本地穷尽检索，5 组关键词 8013 行命中）
> 3. `general-framework-q123/q456/q78-arena-20261209.md`（Lead 三轮 Gemini 交叉，39 篇 arXiv 全验真）
> 4. `prior-work-voi-llm-20261208.md`（12-08 查新，15 篇验真）
> 5. `general-framework-crossval-20261209.md`（Perplexity 44 源独立交叉，节点 A/C 的"无人做过"双源确认）
> 6. `general-framework-manifold-deepening-20261209.md`（D 12-09 指正后的流形三层深化：多变量+复杂流形+极端非凸；sheaf 升为地基，A/C 焊接）
> 7. `general-framework-local-20261209.md`（本地穷尽检索回执，5 组关键词 ripgrep 全库 8013 行命中；信息门禁 Phase 1：负面存在断言的本地侧背书）
> 合计 54 篇 arXiv 验真（HTTP 200 + 标题一致），双源在线覆盖（Gemini + Perplexity）+ 本地穷尽检索——信息门禁闭环：负面断言 = 本地穷尽 + 双源在线。

## 一、D 五个追问的最终回答

| D 的追问 | 答案 | conf |
|---------|------|------|
| ① 排列组合永远可以做但 taste 垃圾，因为不 general？ | **对一半**。taste 垃圾的原因不是"不 general"，是**没产生新的可计算量或新的可证伪命题**。判据：换对象重算 F(X)=排列组合；定义新量 G 或证明新等式 F₁=F₂=general 贡献。idea53 被否正是落在第一类。 | 0.9（arena+Lead 双源一致） |
| ② 停止规则没有组合起来？ | **证实没组合**（DIVA/SAGE/REVOIR/TCA 四家各算各的，TCA 自称统一但统一的是三类摩擦且用熵减当 VoI 代理=理论弱点）。但数学上它们是同一个不等式（Howard 1966 教科书结论）：停止⟺max_e[EVSI(e)−E[c(e)]]≤0，二值情形下翻转点 b†=EVPI 峰值。**统一表述=教科书，新工作=实证对账（benchmark 级，不是理论突破）**。 | 0.9 |
| ③ 信息可以直接变解析微扰展开判 roofline 贡献？ | **前半对，后半有硬伤**。局部二阶+两动作+高斯/线性三条件下：IG 二阶展开**精确等于** ½dᵀFd（Fisher）、翻转概率=Φ(−‖Δ̂‖/√(gᵀΣg))、EVPI 局部=截断正态闭式，三者共享 gᵀF⁻¹g——数学现成且干净。**但 roofline 是 min/max 不可微函数，脊点泰勒失效**，它的贡献分解是活跃约束归因（单侧导数/区间归因），不能塞进 Fisher 二次型。两者可并列不可合并。 | 0.9 |
| ④ 解析形式能拓展到统计/ODE/拓扑/奇怪任务？ | **统计=拥挤**（Blackwell→Ginebra→Callahan&Catanach 已公理化+范畴化，进去=排列组合）；**ODE=计算方法为主**（AMICI/pyPESTO 成熟，PDE-EIG 双重难解 O(T^-1/3)，贡献都是加速非新理论）；**拓扑=真空但前置重**（"期望持久时间写成信息论效用"无成熟形式化，需先建持久图 Fisher 几何）；**sheaf=最短路径真空**（见下）。 | 0.85 |
| ⑤ 对照同样复杂的 NN 看重合/分开，人造结构趋同=可解释性 NN？ | **方向对，只能支持弱版本**。三层证据必须分层说：A 架构-数学层（Cohen CP/HT 张量分解=表达力等价，最强但只说"能不能表示"）；B 特征/回路层（跨架构 SAE MPPC≈0.68-0.69 支持，但 Chughtai ICML 2023 证伪强普遍性：同算法族、表示任意选择，SAE 跨种子重叠仅 30%）；C 比较单位在变（方向/SAE 原子=功能等价非坐标等价）。**"网络内部=人工层次结构"不成立，"功能等价+表达力等价"成立**。MDL-SAE（2410.11179）给层次分解信息论依据：父子特征层级编码总有更低描述长度。 | 0.85 |

## 二、核心结论：general 大统一不成立，但有真空节点；流形深化后 sheaf 升为地基

**arena 调研的 taste 判断（Lead 认同）**：这些领域各自成熟到公理化/范畴化层面，从外面统一它们只会得到浅的组合。纲领的真正价值是**当研究地图**，不是当一个 idea。

**D 12-09 流形深化（关键修正）**：D 指出框架的真实结构是"多变量 + 复杂流形 + 极端非凸"三层，不是单参数欧氏 Taylor。后果（详见 `general-framework-manifold-deepening-20261209.md`）：
1. 极端非凸会打穿 Taylor/协变展开层（收敛域 ρ 小且不重叠，局部展开打不穿全局）。
2. 只有 sheaf 拼合层（H¹ 障碍）在非凸下仍鲁棒 → **sheaf 从"一个理论落点"升为"整个框架的地基"**。
3. 节点 A（sheaf-EIG）与节点 C（解析↔NN 替身）**焊接**：NN 损失景观正是极端非凸流形，NTK lazy/rich 分叉 = 流形展开收敛域边界，分叉后的涌现 = H¹ 拼合障碍。A 和 C 是同一数学结构作用在两类对象上的两面，不再是两个独立选项。

**分级判定表**（arena §7 + Lead 三轮 Gemini 交叉后修订）：

| 动作 | 判定 | 依据 |
|------|------|------|
| 停止规则统一不等式 | ⚠️ 综述级 | Howard 1966 教科书，只做对账 |
| 加性树微扰展开+翻转闭式 | ❌ 排列组合 | idea53 翻版 |
| ODE/PDE 约束 EIG | ❌ 排列组合（除非新近似定理） | 贡献全是计算方法 |
| 持久同调信息效用 | ⚠️ 真空但重 | 前置=持久图 Fisher 几何 |
| **sheaf 上定义 EIG** | ✅ **真空，可做，最干净** | 定理级支撑+可计算载体+无人定义 |
| 非标准任务准则比较理论 | ⚠️ 真空但偏理论 | Blackwell 比较只在经典实验 |
| 人造结构↔NN 大叙事 | ❌ 只能弱版本 | 强普遍性被证伪 |
| **层级 SAE MDL 判据大规模实证** | ✅ 真空，可做 | 停在 MNIST/半合成 |
| **解析↔NN 对齐度/分叉点度量** | ✅ 真空，可做（Q78 新发现） | 单点对照被占满但统一闭环无人做，两指标可机械判 |

## 三、推荐落点（按性价比排序）

### 节点 A（理论，首选）：sheaf 上的 EIG
- **定义**：设计 ξ 的效用 = sheaf 截面上的后验 KL 缩减。
- **为什么最干净**：Ghrist-Hiraoka 2011 主定理（0 阶网络编码 sheaf 上同调 ≅ 合法全局信息流）给定理级支撑；Curry 1303.3255 van Kampen 定理（cellular sheaf/cosheaf，全局截面连通分支结构）+ 可计算化给载体；块拉普拉斯核空间维数=H⁰ 给可计算抓手；discourse sheaf 的可控性/可观测性给现成设计抓手；"局部一致但全局不可拼"（H¹≠0 带环传感网络）的信息价值结构性变化是可证伪命题。
- **引用勘误的勘误（12-09 深夜，IEICE 一手核验，推翻当日 arXiv 单源裁决）**：调研初稿引用的"Ghrist-Hiraoka 定理"**是真实的**——Robert Ghrist & Yasuaki Hiraoka, *Network Codings and Sheaf Cohomology*, NOLTA 2011（IEICE 2011 International Symposium on Nonlinear Theory and Its Applications）, pp.266-269, DOI: 10.34385/proc.45.A4L-C3, https://www.ieice.org/publications/proceedings/summary.php?iconf=NOLTA&session_num=A4L-C&number=A4L-C3&year=2011 。摘要原文（IEICE 一手页）："The main theorem states that 0-th network coding sheaf cohomology is equivalent to information flows for the network coding"，应用于 maxflow bounds/global extendability/network robustness/data merging。**当日"查无此文"的裁决是 arXiv API 单源假阴性**（该文只在 IEICE，不在 arXiv）——教训：负面存在断言必须跨库（arXiv+IEICE/DBLP/Google Scholar）穷尽，单库 0 命中 ≠ 不存在。Curry 1303.3255 仍是有效的支撑文献（van Kampen 定理 + 可计算化），但与 Ghrist-Hiraoka 2011 是**两条独立贡献**，不是同一件事的"正确出处"。
- **双源确认（crossval 回执）**：Perplexity 44 源独立检索确认 4 个子贡献全部 "Appears open"，novelty conf 0.85。精确声明措辞："We define EIG/VoI on the space of sheaf sections and relate its variation to sheaf cohomology, especially H¹-obstructions to global consistency."
- **与 D 原话的对接**：D 说"矩阵的并且中间有空洞的方程"——sheaf 的"洞"（H¹≠0）就是这个的严格代数版本，且块拉普拉斯奇异=信息矩阵不满秩=参数不可辨识，跟 Fisher 退化是同一类现象。
- **风险**：~~Ghrist-Hiraoka 定理原文未逐字核验~~ **已一手核验（12-09 深夜，IEICE 摘要页原文确认，见上"引用勘误的勘误"行）**；剩余前置=先解决"sheaf 截面上怎么定义后验"。
- **流形深化新增前置（D 12-09）**：框架本体是"流形协变展开 + 收敛域 + sheaf 拼合障碍"三层，不是单参数 Taylor。需确定**信息度量 F 在哪个流形、用什么黎曼度量**（候选：Fisher-Rao 统计流形，信息几何标准）——调研没给现成答案，要自己定。sheaf 拼合层（H¹）在非凸下比 Taylor 层鲁棒，是框架地基。
- **工作量**：1-2 个月理论推导 + 小规模数值验证（带环传感网络玩具模型）。

### 节点 B（实证，次选）：停止规则统一对账
- **内容**：DIVA 标量成本/TCA 状态依赖成本/REVOIR 修正分支/SAGEAgent 累加负担代入同一不等式，同批环境比 regret；加"停止边界外生于生成过程"的代码层切断对照（7 模型 9 万 episode 反面证据：LLM 内化 VoI 不可靠，prompt 声明预算反被当配额）。
- **与 D 系统的对接**：这条"停止边界必须外生"直接约束 pfb 的 VoI 框架设计——解析层必须在 LLM 外面。
- **价值定位**：benchmark 级贡献，不是理论突破。可作节点 A 的实证配套。

### 节点 C（新发现，Q78 交叉产物）：解析↔NN 对齐度/分叉点度量
- **内容**：定义两个可机械判的指标——对齐度（解析模型与 NN 在 IO/表征几何拓扑/动力学轨迹上的一致程度）+ 分叉点（NN 出现解析模型无法捕捉行为的阈值=NN 真实复杂性的探针）。
- **为什么可做**：单点对照（NTK/RMT/Hopfield/TDA 分析 NN）被占满，但"带拓扑/统计/ODE 解析模型→NN 可解释替身"的统一闭环无人做（Gemini conf 0.8 + 本地空白判定 + Perplexity 44 源独立确认 6 要素无一被统一闭环做过，conf 0.85）。Perplexity 明确它是 framework-level gap（成分有先例），claim 须保守。
- **风险**：最高——"人造解析结构具体长什么样"要自己设计，且弱普遍性天花板意味着 claim 必须保守。
- **流形深化强 novelty 角度（D 12-09，待查新）**：NTK lazy/rich 分叉 = 流形协变展开的收敛域边界，分叉后 NN 涌现 = H¹ 拼合障碍。这把"对齐度/分叉点"两个指标从经验度量升级为"流形展开 + sheaf 拼合"的几何对象。**"NTK 分叉=收敛域边界"是否有人明确说过——未验证**，归后续 novelty 查新。
- **定位**：节点 A 的理论结果（sheaf-EIG 的解析结构）可以作为这个对照的"人造结构"实例——A 和 C 可以串成一条线（流形深化后二者焊接为同一数学结构的两面）。

## 四、与 D 现有系统的接口

1. **停止边界外生**（节点 B 的约束）→ pfb VoI 框架的解析层必须在 LLM 外，与 D 11 月"记忆检索层可纯 hook、写入裁决需模型"的设计一致。
2. **本地 27b 的 reasoning 预算问题**（MEMORY：reasoning 烧 17k+ 致 content 空）→ 解析框架的价值之一就是把"要不要继续/停不停"的计算从 LLM 内部移到外部机械层——节点 B 的实证正好验证这一点。
3. **flip 闭式 P1/P3（αβσ≤0.4）**= 本方向已验证实例，可作节点 A 的对照基线。
4. **D21-5 证伪 + m3 同调真空**= 节点 A/C 的风险证据（持久同调区分信号/噪声的能力有限，sheaf 路线需绕开这个坑）。

## 五、诚实边界

1. "sheaf-EIG 无人定义"经**双源独立收敛**（Gemini 单源 + Perplexity 44 源独立检索，见 crossval 回执），不是单源孤证；但仍基于检索范围（arXiv/OpenReview/教材/综述/知识库 + Perplexity 44 源），不是穷尽证明；投稿前按 sheaf+information value 关键词人工重跑。
2. ~~Ghrist-Hiraoka 定理原文~~ **已一手核验（12-09 深夜，IEICE 摘要页：Ghrist & Hiraoka, NOLTA 2011, DOI 10.34385/proc.45.A4L-C3，"0-th network coding sheaf cohomology is equivalent to information flows"——当日"查无此文"系 arXiv 单源假阴性，见节点 A"引用勘误的勘误"行）**；Callahan&Catanach EGIG 公理、LANO 180× 仍为二手转述，引用前读原文。
3. 本裁决是**方向裁决**，不是立项书。节点 A 立项前需：①~~Ghrist-Hiraoka 原文核验~~（已完成，IEICE 一手确认该文真实存在）②sheaf 截面上后验定义的形式化草案 ③D 确认是否接受"收缩到专项而非大统一"。
4. idea53 的否决不因本调研改变。

## 六、下一步（待 D 裁决优先级）

- [x] 节点 A 立项前置①：~~Ghrist-Hiraoka 原文核验~~ 已完成（12-09 深夜 IEICE 一手核验：Ghrist & Hiraoka, NOLTA 2011, DOI 10.34385/proc.45.A4L-C3，该文真实存在；当日 arXiv 单源"查无此文"系假阴性）
- [ ] 节点 A 立项前置②：sheaf-EIG 形式化草案（sheaf 截面上后验定义 + 信息度量 F 的流形/黎曼度量选型，可派 arena）
- [ ] "NTK 分叉=收敛域边界" novelty 查新（节点 C 强角度，未验证）
- [ ] D 裁决：A/B/C 三节点的优先级与资源分配
- [ ] IDEA-INDEX 登记：sheaf-EIG（新编号）
- [ ] Qwen4 下载完成后跑 T0 探针第二轮（与 27b/35B-3.6 三模型对比，验证层任务）
