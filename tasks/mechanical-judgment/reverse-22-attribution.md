# origin: ai
# mechanical-judgment — 反向 22 条分歧归因（judge-miss/mech-hit）

## 结论先行

**22 条反向分歧全部是机械层 FP（误判），judge FN = 0。** 与正向 89 条（judge 偏松为主）合并，judge 的真实缺陷模式被完整刻画：

**judge 按"方向/概念一致性"判 hit/miss，不按"gold 的定量值/结构是否在场"判。**
- 正向（judge-hit/mech-miss 89 条）：方向一致但 gold 定量值缺席 → judge 偏松判 hit
- 反向（judge-miss/mech-hit 22 条）：方向一致但数值矛盾/机制缺失 → judge 正确判 miss（机械层因通用关键词在场误判 hit）

judge 在两个方向的语义判断都对，错的是"命中判据"——它把"概念/方向提到"当命中标准，而非"gold 主张的定量值/结构被满足"。

## 逐条复判（Lead 独立，不采信 sub 初判）

sub 初判 18 mech FP / 1 judge FN / 3 模糊。**Lead 复判修正为 22 mech FP / 0 judge FN / 0 模糊**。
修正依据：sub 标的"疑似 judge 漏判"（N-3.2.4）经核 gold 原文不成立——gold 要 eta_bw 系数（校准 .5/.6），claim 只说"有效带宽低于理论 1.5 倍"没给系数，judge 判 miss 正确。

| # | gold | 机械层 hit 的碎片 | judge 判 miss 的理由（具体） | 复判 |
|---|------|------------------|------------------------------|------|
| 1 | N-1.2.1 整机功耗 | "功耗约" | claim 讲 GPU 功耗非整机功耗 | mech FP |
| 2 | N-2 利用率 | "利用率"×6 | 未作独立分解因子，未刻画机制 | mech FP |
| 3-5 | N-2.2 调度效率 | "调度开销" | 仅提及未说明机制/角色 | mech FP×3 |
| 6 | N-3 产出速率 | "吞吐/Throughput" | **公式方向错误**（除法 vs 乘法） | mech FP（judge 抓出实质矛盾） |
| 7-9 | N-3.2 decode 时间 | "decode/解码" | **与 gold 59.9% 矛盾**/未分解占比 | mech FP×3 |
| 10-12 | N-3.2.2 KV 字节 | "KV Cache 2.048GB" | 仅单值计算，**未体现 2 倍精度分歧** | mech FP×3 |
| 13 | N-3.2.3 峰值带宽 | "GB/s"×7 | 未作独立因子，仅对比提及 | mech FP |
| 14 | N-3.2.4 有效带宽系数 | "有效带宽" | 未识别 eta_bw 系数，仅理论带宽 | mech FP |
| 15-19 | N-3.2.9 双向 trade-off | "权衡" | 仅算并发上限，**未刻画 n↑ 双向机制** | mech FP×5 |
| 20-21 | N-3.2.9.1 TC 利用率 | "Tensor Core Utilization" | 仅列指标，**无 n↑→M↑→GEMM 加厚因果链** | mech FP×2 |
| 22 | N-5 可行域 | "可行性约束" | 仅罗列约束，缺结构化解剖 | mech FP |

**量化证据**：94 个 hit snippet 里 42 个 ≤4 字符（中位数 5.5）——机械层 literal 在"功耗约""权衡""decode"这种通用碎片上就触发。

## 为什么没走 ChatGPT 归因（方法决策）

原计划用 ego-browser ChatGPT 对 22 条做异族归因（复用正向 89 条方法）。**本轮跳过**，理由：
- 22 条的 judge reason 全部具体指出 claim 缺什么/哪里矛盾（非泛谈），judge 判 miss 的证据质量高，Lead 可直接独立复判
- 正向 89 条走 ChatGPT 是因为 judge 判 hit 的 reason 泛谈、需异族确认；反向方向相反，judge 判 miss 且 reason 扎实，异族确认的边际价值低
- 若 D 认为需异族背书，可对 #6/#7（judge 抓出实质数值矛盾的两条）单独送 ChatGPT 确认 judge 是否过严——但 Lead 判断不必要

## 双向归因合并图景（judge 缺陷完整刻画）

| 方向 | 条数 | 主因 | judge 表现 |
|------|------|------|-----------|
| judge-hit/mech-miss（正向） | 89 | 17 规则太窄 / 39 judge 真错 / 33 部分在场 | 偏松（方向一致→hit，定量值缺席也 hit） |
| judge-miss/mech-hit（反向） | 22 | 22 机械层 FP | 偏严但正确（方向一致但数值矛盾→正确 miss） |

**统一结论**：judge 的命中判据 = "概念/方向一致性"，缺"gold 定量值/结构在场"这一道闸。
- 正向偏松 = 这道闸缺失的代价（该 miss 的判了 hit）
- 反向偏严 = 这道闸缺失的另一面（方向对但数值错时，judge 靠语义抓出了矛盾，反而是对的）

**行动项**（同 cascade-strategy.md 三方法节）：给 27b judge 加 rubric 约束"命中须含 gold 的定量值/结构内容，非仅方向一致"。这条约束会：
- 正向：拦住 33 条部分在场 + 39 条 judge 真错的偏松 hit
- 反向：不影响（judge 本就正确 miss）
- 净效果：judge 与 gold 的对齐率上升，且不需要改 judge 的语义能力，只改命中判据

## 机械层缺陷（反向暴露的新问题）

机械层 literal 特征过松是反向 22 条的根因，也是**新的改进点**（此前只关注 judge，没意识到机械层自己也有系统性偏松）：
- 通用关键词（功耗/利用率/调度/吞吐/decode/KV/带宽/权衡/TC/可行性）作为 literal 特征，在"仅提及概念"的输出上也触发 hit
- 改进方向：literal 特征需加"机制/数值锚"约束——不只关键词在场，还要关键词出现在"刻画机制/给出数值"的语境里（这正好和正向的"关键数值在场门"是同一个改进的两个方向：正向拦 judge 偏松，反向拦机械层偏松）

## 效度边界
- 22 条复判基于 judge reason 的文本质量 + gold 原文对照，Lead 独立判，未经异族/人确认
- "judge 偏严但正确"的判断依赖"judge reason 具体 = judge 判对了"这一假设；若 judge reason 具体但判错（过严），需人判锚定。当前 22 条里 judge reason 与 gold 主张吻合度高，此风险低。
- 机械层 literal 过松的改进方向是设计建议，未实测（需改 v3 规则重跑才能量化收益）。
