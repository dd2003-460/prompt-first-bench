# idea · oood-general-probe（状态机核的 general 性最小探针）
# origin: ai · 2026-12-08 补写（自 design.md + report.md 抽取；原 decomposition.md 时间线丢失，见 data.md）

## 命题
D 2026-11-27 质疑："prompt 不 general，没认真想过什么是 general / 怎么到 AGI"。
代码直读坐实：SM 控制流核结构上 domain-free，questions/ 全属研究/硬件/AI 域族
→ **"SM 有效"是域内胜任证据，不是 general 证据**。
本探针 = 最短决定性路径：同核（生产 prompt 一字不改）× 一个从未调过的域
（气象物理·因果解释结构）× 裸 27b 单发对照。

## 可证伪预言（design.md §S5，跑前定死三态）
- transfer：SM 核在陌生域仍能产出健康分解（机制覆盖不降、L1 不漂移）
- handcrafted：只在域内有效，OOD 域退化
- inconclusive：判据不足以区分
判决判据 = 预注册四必要条件（oood-battery-spec.md，Q10-Q15 六域电池）。

## 半判决（report.md，气象域 OOD 列）
**剥离域味未伤 OOD 表现**：S1（域中性 prompt）4/4 机制覆盖 = S0 = 裸基线，
L1=5 健康，自发产出正确分解谱系；调用更少且快 38%。
即：prompt 里的域味例子不是 OOD 能力的破坏因素（格1 负资产判决，kernel-config-split.md）。
⚠️ 素材缺口：INDEX.md 指向的权威时间线 decomposition.md（S0→K 系列→R5a→R5e→R6 判决链）
在仓内不存在，R6 最终判决（12-02）与 R6 载体错位纠正（12-03）的原文无法找回。
