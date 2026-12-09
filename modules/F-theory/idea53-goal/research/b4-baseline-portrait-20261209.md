# B4 竞品基准画像：2509.16865 + 2601.19924 正文提取（2026-12-09）

> origin: ai（Lead 正文一手提取，arxiv.org/html 全文抓取，非摘要转述）
> 任务来源: pivot-verdict-20261209.md 任务表 B4
> 目的: 提取两篇竞品基准的 task 分布与成本口径，确认"统一对称基准（质量+成本联合核算）"缝隙是否被其自身覆盖

## 一、2509.16865《Large Language Models as End-to-end Combinatorial Optimization Solvers》(NeurIPS 2025)

| 维度 | 内容 |
|------|------|
| 任务域 | 7 个 NP-hard 组合优化（CO）问题（TSP 等），**纯 OR 域** |
| 模型池 | GPT-4o / Claude-3.5-Sonnet / DeepSeek-R1 / DeepSeek-V3 / 微调 7B LLM —— 闭源 API + 自有微调，**无本地自托管小模型** |
| 质量口径 | feasibility rate + optimality gap（1.03–8.20%） |
| 成本口径 | **无**。全文检索 API cost / token cost / pricing / billing / dollar 均无命中——只报质量，不报 LLM 调用成本 |
| 判分 | 对照 best-known solution 算 gap（数值真值来自文献/精确解） |

## 二、2601.19924《OPT-Engine: Benchmarking the Limits of LLMs in Optimization Modeling via Complexity Scaling》(ICML 2026)

| 维度 | 内容 |
|------|------|
| 任务域 | 10 个问题类 = 5 MIP + 5 LP，**纯线性/整数规划域**；复杂度缩放轴（规模扩大测退化） |
| 模型池 | GPT-5 / o1 / Gemini / DeepSeek-V3.2 / **Qwen3-4B**（有小模型，但 4B 且是 RLVR 后训练臂） |
| 质量口径 | feasibility/accuracy rate + optimality gap，avg@10 |
| 成本口径 | **无**。同样不报 API/token 成本；"cost" 一词全文只出现在问题语义（ordering/holding/shortage cost） |
| 判分 | 数值解对照精确解（\|y−y*\|/\|y*\|<1e-3 判成功） |

## 三、对照表（我们的题/口径 vs 两家）

| 轴 | E2E-CO | OPT-Engine | 我们（idea57 转向） |
|----|--------|-----------|-------------------|
| 域覆盖 | CO（NP-hard） | LP/MIP | 硬件 TCO（T0）+ 拟扩 ≥2 域 |
| 本地自托管小模型 | ✗ | 部分（4B RLVR 臂） | ✓ 27b / 35B-A3B 自托管 |
| 机械数值 judge（无 LLM judge） | 数值 gap（对照精确解） | 数值 gap（对照精确解） | ✓ 符号公式→机械代入 |
| **质量+成本联合核算** | ✗ 无成本 | ✗ 无成本 | ✓ 立身点 |
| 跨任务类型对称 | ✗ 单域 | ✗ 单域 | ✓ 目标 |

## 四、缝隙裁决

**"统一对称基准（质量+成本联合核算，跨任务类型）"仍 open。conf 0.75→0.85**（C3 摘要层 0.85 + B4 两篇正文一手确认"无成本口径"，证据从摘要升级到正文）。

差异化精化（B4 后修正）：
1. "小模型"本身不是新数据点——OPT-Engine 有 Qwen3-4B 臂。我们的差异化收窄为三点：①**成本-质量联合核算**（两家都没有）②**本地自托管**（他们的"小模型"是 API 上的 4B，不是自托管成本结构）③**跨域对称**（两家都锁死 OR 域，我们是硬件 TCO 起步的多域设计）。
2. 两家的判分都依赖精确解/best-known——我们的机械 judge 走"符号公式代入"路线，对无精确解的域（硬件 TCO）是唯一可行判分方式，这是域选择的内在要求不是装饰。

## 五、探针可比性声明（r1 vs r2 口径差异）

- r1（12-08, translation-probe-20261208.json）：27b / 35B-A3B 均 spearman 1.0，rel_err 0.67 / 0.89。
- r2（12-09, translation-probe-20261209-qwen4.json）：prompt 新增符号名锁定（"符号必须用原有名字，禁止自造同义词"）→ 35B-A3B(Qwen4) 写 `pre_flops` 违规 → NUMERIC_FAIL；宽容复算 spearman 0.8，且漏 KV cache decode 项（~50% 低估，物理含义错误）。
- **两 run prompt 版本不同，跨 run 不可直接比**。"27b > 35B-A3B"的结论限 r2 口径（符号锁定 prompt）成立；r1 口径下两者排序都 1.0。A5 扩题必须统一 prompt 版本，r1/r2 差异本身可作为"符号约束强度"的消融臂（若保留）。

## 六、对 A5 的输入

- 扩题域选择：至少 1 个 OR 域（与两家同域可比，证明我们的机械 judge 在精确解域也能对齐）+ 1 个非 OR 域（硬件/物理，证明跨域对称）。
- 每题判据：spearman + rel_err + 成本（tokens×自托管成本）落盘，三列齐全才算"联合核算"数据点。
