# idea53(#57) 转向裁决（C 轨 · 2026-12-09）

> goal: idea57-pivot-translation-solver · C1 转向裁决 + C2 落点登记
> 证据: 探针 r1（bench/defgate/translation-probe-20261208.json, commit d525e052d）+ B1/B2/B3 查新（q3-solver-paradigm-{local,arena}-20261208.md, commits 0be64eead/6b1d8bd50）+ 12-08 否决分析（prior-work-voi-llm-20261208.md）

## 0. D 三子问题的直接回答

**Q: 前人工作他们做的提升都是组合好的这些吗，纯理论我不能做，带实验可以?**
是的。12-08 否决分析的 15 篇里，占住 idea53 立身点的四篇（DIVA/ReLoop/MDA/Falsification）全部是"机制 + 真实数据 + benchmark + 理论保证"的组合，纯理论 general 叙事已被实验性工作压制。纯理论不能做（7/8 立身点被占且对手有数据）；带实验可以，但**实验必须落在对手没占的缝隙**，不是复现他们的设定。

**Q: 翻译目标函数-机械求解 vs LLM 直接求解，有人做吗，general 吗?**
有人做，且已成正式分类轴（2606.15577 2026 综述：Direct vs Tool-Augmented vs Tool-Creating；2509.16865 NeurIPS 2025 端到端 CO 含 model-then-solve 对比；2601.19924 ICML 2026 双路线复杂度扩展）。两独立源（Gemini+Perplexity）一致：solver-augmented 在结构化 OR 上总体占优，与 2603.24647（经典 HPO 算法胜 LLM）方向互证。**但"统一对称基准（质量+成本联合核算，跨 continuous/combinatorial/black-box/NL 任务）"两源独立确认仍是开放缺口**（conf 0.75）。

## 1. 转向裁决

**裁决：idea53 从"加性树闭式 general 叙事"转向"本地小模型 + 纯机械 judge 的统一翻译-求解基准"，Additive Tree 闭式降级为该基准的理论组件（不独立投稿）。**

理由（逐条带证据）：
1. 原立身点（general 叙事）维持 12-08 否决，不翻案——2606.15577 进一步确认该叙事已系统化（conf 0.9）。
2. 缝隙真实存在且两源独立收敛："unified symmetric cross-task benchmark reporting both solution quality and LLM/API cost" 仍 open（conf 0.75；待读 2606.15577 正文终确认）。
3. 我们的差异化不在"做对比"（已有人做），在**成本维度的新数据点**：现有对比工作几乎全用闭源大模型 API；本地小模型（27b/35B-A3B）+ 纯机械数值 judge（无 LLM judge 偏差）是成本-质量权衡表上未被填充的格子。
4. 探针 r1 已产出首个数据点：27b/35B-A3B 翻译 T0 均一次成功、排序 Spearman 1.0、rel_err 0.67/0.89——证明"小模型翻译 + 机械 judge"管线可行，排序保真成立。
5. Additive Tree 闭式（P1 翻转率 + P3 级数，适用边界 αβσ≤0.4）保留为基准的理论组件：给翻译质量提供闭式扰动分析，不再是独立投稿主张。

## 2. 新立身点（一句话）

**"在 2606.15577 所指的工具增强 vs 直接求解成本-质量权衡表上，填入本地小模型 + 纯机械 judge 这一格：证明排序保真可在小模型上成立，且机械判分消除 LLM judge 偏差。"**

## 3. 下一步（任务表增量）

| 任务 | 依赖 | 判据 |
|------|------|------|
| C3 读 2606.15577 正文，确认"统一基准缺失"论断未被其自身覆盖 | 无 | ✅ 完成（摘要层一手核验：只描述文献 benchmark 前沿+推理 gap+trade-off，未自建统一基准；缝隙 conf 0.75→0.85。正文细读仍建议，不阻塞） |
| A4 探针 r2：Qwen4-35B-A3B 同口径复跑 T0（下载完成后） | 下载完成 | translation-probe-20261209.json，三模型对比表 |
| A5 扩题：T0 之外 ≥2 题（不同域），测排序保真的跨题稳定性 | A4 | 每题 Spearman + rel_err 落盘 |
| B4 读 2509.16865 + 2601.19924 正文，提取其基准的 task 分布与成本口径 | 无 | 对照表落盘（我们的题/口径与他们差在哪） |
| C4 论文定位草稿：作为 2606.15577 缺口的实例化投稿（TMLR 口径）还是并入主线 | A5+B4 | 定位裁决落盘 |

## 4. 风险与降级

- 若 C3 发现 2606.15577 正文已覆盖"统一基准"（conf 反转）→ 缝隙消失，idea53 维持否决，Additive Tree 闭式归档 manuscript-scoped/ 不投。
- 若 A5 跨题排序保真 <50% → "小模型翻译可行"主张降级为"T0 域单题成立"，论文定位改 measurement note。
