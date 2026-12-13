> 更新：main 4f7c7021a 已提供 canonical `bench/gold/tree.json`，56 节点来源登记见 `tasks/T0-COST-PERF-result/gold-56-provenance.md`；下文为先前阶段历史，尚未获得独立 Reviewer 回执。

# T0 · 02 研究记录（暂行；独立 Reviewer 与 Gemini 扫描待 Lead）

执行日期 2026-12-13 UTC。任务书修订后明确由 Lead 代跑 Gemini+battle；本阶段仅先收集可用一手来源与算法线索，不声称完成 02 门禁。先前普通搜索探针早于 Gemini 已在 BLOCKED.md 披露。本文检索仅作可独立完成的先行工作。共同限制：厂商规格为峰值非系统测得性能；公开工作负载与本题不同，不能直接迁移 benchmark 倍数或市场价格。

## 已直接读取的论文摘要（编号、标题、日期均经 arxiv 页面核验）
- Kwon 等，PagedAttention (2023), https://arxiv.org/abs/2309.06180 ：缓存分块与共享、管理碎片，实验条件下吞吐提高；不是保证本题的结果。原始论文、一手，作者实现偏差可识别。
- Dao 等，FlashAttention (2022), https://arxiv.org/abs/2205.14135 ：IO-aware 分块精确注意力，降低 HBM 访问；长上下文注意力算术并未消失。一手，算法条件需要符合实现。
- Zheng 等，SGLang (2023/2024), https://arxiv.org/abs/2312.07104 ：RadixAttention 做跨调用 KV 复用；一手，报告的是论文任务而非本题。
- Gu & Dao，Mamba (2023/2024), https://arxiv.org/abs/2312.00752 ：选择性状态空间、线性序列扩展；不证明 27B 特定任务合格率。一手，注意模型和任务可迁移性。

## 搜索得到的其他一手来源线索（未逐页人工核验，勿当已通过验收的编号）
- NVIDIA H200 厂商规格 https://www.nvidia.com/en-us/data-center/h200/ ：141 GB / 4.8 TB/s；非采购价格或本地功耗。
- AMD MI300X 厂商规格 https://www.amd.com/en/products/accelerators/instinct/mi300/mi300x.html ：192 GB / 5.3 TB/s；OAM 实际系统部署限制不能忽略。
- NASA 封装与热循环指南 https://nepp.nasa.gov/docuploads/77082CF9-CD35-4B5F-9CAE5004DE386E64/Guidelines%20for%20using%20PEMs.pdf ，循环疲劳与不同机理参数；搜索摘要可读，待核原文适用性。
- 处理器可靠性建模 https://blaauw.engin.umich.edu/wp-content/uploads/sites/342/2017/11/267.pdf ：热循环和电迁移压力累积；搜索摘要可读，待核原文及 GPU 适用性。
- DRAM 大规模现场观察 https://cacm.acm.org/research/dram-errors-in-the-wild/ ：机器/部件异质，不能把旧 DDR 数值当 GPU/HBM 的现场故障率；作者现场数据，一手研究，特定年代和机群选择偏差。

## 排查路径与开放项
公开搜索覆盖 shared prefix、IO-aware attention、状态空间、MoE、器件疲劳、电迁移、显存带宽和故障现场研究；仅四个具体 URL 做页面读取，遵守根 loop/02 的 fetch 次数界限。当前无 Gemini 搜索扫描、无 battle；价格、完整候选可采购性、各设备 64K 20tok/s 实测、故障与任务通过率均未验证。gold 原件的 56 节点未在本仓定位；`bench/rubric-v3/ablation/gold-tree.md` 自称废弃且不是 56。不得跨仓取用或把旧树伪装原件。

## 本轮来源与回执状态（更新）
- 已读 AMD 7900 XTX 与 NVIDIA A100 官方规格、vLLM prefix caching 与 Mooncake；V100/4090/3090/MI300X/H200 补充依据和精度/板卡口径见 `T6-HARDWARE.md`，搜索结果不等于完整原文核验。
- 搜索显示 vLLM v0.7.0 硬件最低 CC7.0，而 current 文档最低 CC7.5；V100须指定版本及 CUDA/backend，不能一概保证支持。
- 暂无 Gemini provider、异族核查或独立 Reviewer 回执。阶段记录仅是可复算工作的日志，非通过 gate 的声明。
