# OR 域查新回执（Gemini 4 + 联网搜索 · B2 轨）

> goal: idea57-pivot-translation-solver · 轨B2
> 时间: 2026-12-09 · 载体: ego-browser → gemini.google.com（已登录，联网搜索开启）
> 前置: B1 本地穷尽检索确认 OR 域本地零覆盖（q3-solver-paradigm-local-20261208.md）

## 检索范围

- 载体: Gemini（Google 内置联网搜索）
- 核心 query: "LLM 把优化题翻译成目标函数再交给数值/机械求解器 vs LLM 直接求解，OR/数值优化/LLM-as-optimizer 域有无系统对比？NL4OPT/OptiMUS 是否做过正面范式对比？2024-2026 arXiv/NeurIPS/ICML/AAAI 成本-质量对比，给 arXiv ID"
- 检索时间: 2026-12-09 (ISO)

## 命中文献验真表（7 篇全部 arXiv HTTP 200 + 标题匹配）

| # | arXiv ID | 标题 | 年份 | 核心对比轴 | 是否正面比较"翻译+求解 vs 直接求解" | 验真 |
|---|----------|------|------|-----------|-----------------------------------|------|
| 1 | 2606.15577 | LLMs as Optimizers: A Survey of Direct vs. Tool-Augmented Approaches and Their Performance Frontiers | 2026 (MIPRO) | 明确区分 Direct / Tool-Augmented / Tool-Creating 三范式，对比最优性认证/可解释性/鲁棒性/成本权衡 | **是（最贴切综述）** | ✅ HTTP 200 |
| 2 | 2509.16865 | LLMs as End-to-end Combinatorial Optimization Solvers | 2025 (NeurIPS) | 端到端 LLM 直接求解 CO，实验含 model-then-solve + 传统求解器对比 | **是（含 model-then-solve 对比）** | ✅ HTTP 200 |
| 3 | 2601.19924 | OPT-Engine: Benchmarking the Limits of LLMs in Optimization Modeling via Complexity Scaling | 2026 (ICML) | 复杂度扩展下评估端到端推理 vs 求解器集成两条路线 | **是（双路线复杂度扩展）** | ✅ HTTP 200 |
| 4 | 2605.25246 | FrontierOR: Benchmarking LLMs' Capacity for Efficient Algorithm Design in Large-Scale Optimization | 2026 | 大规模 OR 上 LLM 生成高效算法+自进化搜索，对照 Gurobi | 部分（质量-时间效率，非双范式对称） | ✅ HTTP 200 |
| 5 | 2309.03409 | Large Language Models as Optimizers (OPRO) | 2023 (ICLR 2024) | LLM 直接作为优化器迭代搜解的奠基工作 | 否（是"直接求解"一侧的代表基线） | ✅ HTTP 200 |
| 6 | 2405.13144 | LLMs for Mathematical Modeling: MAMO (Bridging Natural and Mathematical) | 2024 | 用求解器做精确答案校验的建模基准 | 否（建模侧，求解器做校验） | ✅ HTTP 200 |
| 7 | 2405.17743 | ORLM: Customizable Framework for Automated Optimization Modeling | 2024 | 合成数据微调中小模型做自动建模替代闭源大模型 | 否（建模侧） | ✅ HTTP 200 |

## 对比轴 novelty 判定（初判 · 待第二源交叉）

**核心结论（Gemini 单源 · conf 0.7）**：
- "翻译目标函数 + 机械/数值求解 vs LLM 直接求解"这条对比轴**已被正面研究**，不是空白。
- 最强证据：2606.15577（2026 综述）已把 Direct vs Tool-Augmented 作为正式分类轴系统梳理；2509.16865（NeurIPS 2025）做了端到端直接求解 vs model-then-solve 的实验对比；OPT-Engine（ICML 2026）做了双路线复杂度扩展基准。
- **但仍有缝隙**（Gemini 明确指出）：严格意义上把两范式放在**统一跨任务基准**上做"成本(Token/推理/训练开销)—质量(可行性/最优间隙)"的**对称双盲**全量对比，独立论文仍偏少。多数工作把一派当主线、另一派只当弱基线。

**对 idea53 pivot 的含义**：
- ❌ "这条轴没人做" 的纯 novelty 主张**不成立**（被 2606.15577 / 2509.16865 / 2601.19924 占据）。
- ✅ 但"统一基准 + 对称双盲 + 成本-质量联合核算"的缝隙**可能仍可占**——这正是我们翻译探针（机械 judge 数值对比）能切入的角度。
- 待第二源（Perplexity/ChatGPT）交叉确认上述缝隙判断，避免单源偏差。

## 第二源交叉（Perplexity · 2026-12-09 · 同 query 英文轻改写）

**两源一致性：高（2 独立源一致 → conf 升至 0.85）**

Perplexity 短结论（原文要点）：
- "Yes—there is now a small but growing body of work comparing direct LLM optimization (OPRO-style) against LLM-formulation-plus-solver pipelines."
- 证据**倾向 solver-augmented** 在结构化 OR 问题上占优（规模/约束复杂度上升时）；direct LLM 在小规模/低维/prompt 优化任务上有竞争力，但在可行性/最优性/成本上随规模变弱。
- **"a single unified, symmetric cross-task benchmark reporting both solution quality and LLM/API cost for both paradigms across continuous, combinatorial, black-box, and NL OR tasks still appears to be an open gap."** ← 与 Gemini 的缝隙判断**独立收敛**
- 确认 2606.15577 真实存在（Peran, Hobor, Kovač, Brčić; 6 页 MIPRO 2026），三范式分类（Direct / Tool-augmented / Tool-creating）+ 成本-质量权衡表：direct 需多次调用成本高，tool-augmented 仅需 1-10 次调用且模型正确时可证明最优。

**两源共同确认的承重结论**：
1. ✅ 对比轴**已被正面研究**（非空白）——2606.15577 综述 + 2509.16865 + 2601.19924
2. ✅ solver-augmented（翻译+求解）在结构化 OR 上**总体占优**——与我们探针 r1 结果（小模型翻译+机械 judge 排序保真）方向一致
3. ✅ **统一对称基准（质量+成本联合核算）仍是开放缺口**——两源独立收敛，这是 idea53 pivot 的可占缝隙

**分歧点**：无实质分歧（两源对"轴已占 + 缝隙仍在"的判断一致）。

## B3 novelty 判定（Lead · 综合 B1+B2+两源交叉）

| 主张 | 判定 | conf | 依据 |
|------|------|------|------|
| "翻译+机械求解 vs LLM 直接求解"轴无人做 | **不成立** | 0.9 | 2606.15577(2026综述)/2509.16865(NeurIPS25)/2601.19924(ICML26) 已正面研究；两源一致 |
| 纯理论 general 叙事（idea53 原立身点） | **被占** | 0.9 | 12-08 否决分析(7/8 立身点被占) + 2606.15577 已系统化该叙事 |
| **统一对称基准 + 成本-质量联合核算** | **缝隙可占** | 0.85（C3 升级：2606.15577 摘要一手确认只描述"基于文献 benchmark 的性能前沿"+推理 gap+trade-off，未自建统一基准，缝隙未被其覆盖） | 两源独立收敛"unified symmetric cross-task benchmark 仍 open"；C3 摘要核验完成 |
| 我们的切入点（小模型翻译+机械数值 judge，T0 域） | **差异化角度** | 0.7 | 现有工作多用大模型/闭源 API；我们用本地小模型(27b/35B-A3B)+纯机械 judge（无 LLM judge 偏差），是成本维度的新数据点 |

**对 idea53 pivot 的方向建议**（待 C 轨裁决落盘）：
- ❌ 不能主张"这条轴没人做"的纯 novelty
- ✅ 可主张：**"本地小模型 + 纯机械 judge 的统一翻译-求解基准"** 作为 2606.15577 所指缺口的一个具体实例化（continuous/GPU-cost 域），贡献 = 成本维度数据点（小模型 token 成本 vs 闭源 API）+ 无 LLM-judge 偏差的机械判分
- 探针 r1 数据（27b rel_err 0.67 / 35B rel_err 0.89，排序 Spearman 1.0）是该基准的首个数据点

## 与 B1 本地回执的交叉

- B1 命中的 8 处均为 LLM 信息搜寻/显式决策模型域，**无一覆盖 OR 求解范式对比轴**——与本次联网查新互补（本地真空，网络已覆盖）。
- B1 提到的 autoresearch 2603.24647（LLM vs 经典 HPO）是 HPO 域，本次 Gemini 未直接命中，需单独核验（见下）。

## 待办

- [ ] 第二源交叉（Perplexity 或 ChatGPT，同 query 轻改写）→ 确认"缝隙仍可占"判断
- [ ] 核验 2603.24647（B1 提到的 HPO 对比文献）
- [ ] 读 2606.15577 摘要全文，确认其"统一基准缺失"论断的确切表述（决定 idea53 切入点是否被该综述已覆盖）
