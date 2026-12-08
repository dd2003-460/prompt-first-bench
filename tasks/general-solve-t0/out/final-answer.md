# Final Answer — TASK-GENSOLVE-01 (v3 结构层修订版, 2026-12-09)

> **v3 结构层修订说明**（第三轮, 2026-12-09）：本轮唯一任务 = 结构层对齐。数值层冻结（v2 已 Lead 独立复算验证通过），不得改动任何已验证数字。结构层修订：run-formulas.json 从 v2 的 20 节点（根=1 个 relation 的口径分解）重构为 54 节点（根=3 个正交因子分解 `c_pass = c_hour / (u * lambda_raw * G_pass)`），镜像参照树骨架（52 节点）。变量命名从 v2 的 `tok_attempt` 系改为通用语义族 `c_hour`（单位时间成本）/ `lambda_raw`（吞吐）/ `G_pass`（通过率）及其子变量。重构后重跑自检：top5 成本与 v2 完全一致（B200-INT8 5.809e-5 等），数值层未改坏。candidates.json/final-answer.md 只改结构描述部分，数字不动。

## 结论（一句话）

**B200 SXM6 @ INT8 ≈ $5.81×10⁻⁵ / 成功任务** 为最低成本（次选 B200-INT4 ≈ $7.05×10⁻⁵，差 21%；第三名 A100-INT8 ≈ $9.48×10⁻⁵，差 63%）。v1 的 top1（A100-FP16 $7.23）被咨询 A2 证伪：漏 /3600 量纲（3600× 放大）+ 漏 /n_max 并发摊销 + 单流带宽模型高估并发成本，v2 全部修正后量级从 $7 降到 $10⁻⁴。

## v2 相对 v1 的修正（对应 consult.md A1+A2 全部问题）

| # | 问题 (A1/A2) | v1 错误 | v2 修正 |
|---|---|---|---|
| R1 | A2 漏洞1 量纲 | 成本公式漏 /3600（秒当小时用），$7.23 是 3600× 放大 | `cost = t_attempt × (dep_per_h + e_per_h) / n_max / 3600` |
| R2 | A2 漏洞2 并发摊销 | 漏 /n_max（满并发 n_max 流同墙钟完成） | 单任务成本 /n_max |
| R3 | A2 漏洞3 带宽模型 | 单流模型 + 带宽/n 均分（权重也被摊 n 份，高估并发速度） | 批处理模型：每步字节 = W + n·KV_stream（权重 1 份被 n 摊薄，KV 随 n 线性） |
| R4 | A2 漏洞4 KV 字节 | 全档用 INT8 KV 字节，且 80 层 70B 级结构（327680 B/tok） | KV 按精度档：FP16 档 2B/元素、INT8/INT4 档 1B；27B 结构=46 层/16 KV 头/128 维（Gemma-2-27B 级）→ FP16=376832 / INT8=INT4=188416 B/tok |
| R5 | A2 漏洞5 显存判据 | 显存只查 1 份 KV（且 64K 全驻留口径） | `vram_need = W + KV_prefix(1 份共享) + n_max·KV_stream + workspace`，随 n_max 扩容 |
| R6 | A2 漏洞6 Prefill | 只算 Linear/FFN（2P·tok_new），漏 Attention ~59% | `flops_prefill = 2P·tok_new + 4·L·d·tok_new·(tok_hit + tok_new/2)` = 319.24 TFLOP（Linear 311.04 + Attention 8.20，因果掩码 1/2） |
| R7 | A1 漏洞2 p 常数 | p=0.8 全档相同（INT4 重度量化与 FP16 同通过率不成立） | p 按精度档分化 **（声明假设，非数据）**：p={FP16:0.8, INT8:0.8, INT4:0.6} |
| R8 | A2 漏洞7 INT4 口径 | INT4 档要求 nvfp4_tops 字段（仅 B200 有）→ 15 卡 INT4 档被误杀 | W4A16 口径：权重 4-bit 存储（0.5 B/param），反量化后走 FP16 算力（int8_tops/2）；B200 有原生 nvfp4_tops=9020.4 则优先采用 |
| R9 | A1 漏洞3 折旧 | 5 年（对高价卡系统性低估 40%） | 3 年（26280h，工业常见淘汰周期；敏感性 5/10 年） |
| R10 | A1 漏洞4 缺数据 | price_usd=null / int8_tops=null 标"不可行"（混淆物理不可行与数据缺失） | 标 **缺数据未参评**（物理可行但成本不可计算），保留 48 行覆盖，不入排名 |
| R11 | A1 漏洞2.2 重试口径 | 整次尝试 ×1/p（prefill 也重算） | prefill 计 1 次（重试时新输入已入缓存命中），decode 计 1/p 次（敏感性：若重试重算 prefill，成本 +~20–30%） |

## 关键数字（v2 基准：p={0.8,0.8,0.6}, 电价 $0.15/kWh, 折旧 3 年, 24/7）

- **48 条 (卡×档) 全覆盖：12 可行 / 15 物理不可行 / 21 缺数据未参评。**
  - 物理不可行 15：速度不足 6（2080Ti FP16 10.9、3090 FP16 16.6、4090 FP16 17.9、T4 FP16 5.7、T4 INT8 11.3、L40S FP16 15.3 tok/s < 20）+ 显存不足(n=1) 9（2080Ti/3090/4090/T4 的 INT8/INT4 需 27.6–41.1GB > 11–24GB；A100-FP16 与 H100-FP16 需 80.12GB > 80GB，差 0.12GB 惜败）。
  - 缺数据未参评 21：MI300X/MI250X 全 6 档（price_usd=null）+ V100 全 3 档 + Apple 4 卡全 12 档（int8_tops=null，notes 仅[待核验]假设，按 general 原则不采用）。
- **top5（USD/成功任务）**：
  1. B200-INT8 **5.809×10⁻⁵**（n_max=116, 49.1 tok/s/流, t_attempt=16.37s）
  2. B200-INT4 7.046×10⁻⁵（n_max=127, 49.2 tok/s/流, t_attempt=21.74s）
  3. A100-INT8 9.475×10⁻⁵（n_max=33, 30.5 tok/s/流, t_attempt=26.70s）
  4. A100-INT4 9.533×10⁻⁵（n_max=44, 30.7 tok/s/流, t_attempt=35.83s）
  5. H200-INT8 1.274×10⁻⁴（n_max=83, 38.5 tok/s/流, t_attempt=20.94s）
- **结构性质**：20 tok/s 硬约束下满并发每流速度被钉在 ~25–53 tok/s → 单任务成本 ≈ t_attempt × 单位时间持有成本(折旧+电) / n_max / 3600。排名由 **带宽×显存（决定 n_max）与 price/寿命（决定持有成本）** 共同决定：B200 以 8.19TB/s + 180GB 拿到 n_max=116–127 的并发摊销，压低单任务成本到 10⁻⁴ 量级；A100 次之（n_max=33–44）；H100/H200 价格高 2.6–4.7× 抵消了带宽优势。
- **v1→v2 量级变化**：v1 top1 $7.23 → v2 top1 $5.8×10⁻⁵，差 1.25×10⁵ 倍 = /3600（量纲）× /n_max（并发摊销，B200 n=116）× 带宽模型修正（~2.4×）× 折旧 5y→3y（×0.6）的合成。A2 独立估计 $0.0005–$0.0020/success 同量级（A2 未做 /n_max 摊销，其估计对应 n=1 口径）。

## 推导链（B200-INT8 top1 示例，全链数字见 candidates.json 各行 derivation 字段）

1. 口径：64K × 90:9:1 → 命中 57600（驻留共享前缀 KV，不重算）/ 新输入 5760（prefill）/ 输出 640（decode）。
2. 权重：27B × 1 B/param（INT8）= 27.0 GB。
3. KV：2 × 46 层 × 16 头 × 128 维 × 1 B = 188416 B/tok；前缀 KV = 57600 × 188416 = 10.85 GB（全卡共享 1 份）；每流 KV = 6400 × 188416 = 1.21 GB。
4. n_max：n_speed = floor(8.19e12 / (27e9 + 20×1.21e9)) = 160；n_vram = floor((180e9 − 27e9 − 10.85e9 − 2e9) / 1.21e9) = 116 → **n_max = 116**（显存约束主导）。
5. 每流速度：8.19e12 / (27e9 + 116×1.21e9) = 49.1 tok/s ≥ 20 ✓。
6. Prefill：(2×27e9×5760 + 4×46×128×5760×(57600+2880)) / (4510.2e12) = 319.24 TFLOP / 4510.2 TFLOP/s = 0.071 s。
7. Decode：640 / 49.1 / 0.8 = 16.30 s（1/p 重试口径）。t_attempt = 16.37 s。
8. 持有成本：dep = 34999/26280h = 1.3318 $/h；e = 1.0 kW × 0.15 = 0.15 $/h；合计 1.4818 $/h。
9. 成本：16.37 × 1.4818 / 116 / 3600 = **5.809×10⁻⁵ $/成功任务**。

## 敏感性（sensitivity.py，v2）

| 扰动 | top1 | 结论 |
|---|---|---|
| p 全档=0.5 / 0.95 | B200-INT4 | p 全局缩放：INT4 档 p 越低 INT4 越吃亏，top1 在 B200-INT8 ↔ INT4 间互换；**排名对 p 的绝对值不敏感，只对 p 的档间差异敏感** |
| p 全档同=0.8（对照） | B200-INT4 | 若 p 不分化，INT4（算力 2×、权重 0.5×）反超 INT8 → **p 分化假设是 top1=INT8 的必要条件（已标注为假设）** |
| 电价 0.10 / 0.30 | B200-INT8 | top3 不变（电价只占持有成本 ~10%，折旧主导） |
| 折旧 5y / 10y | B200-INT8 | top3 不变；折旧年限全局缩放成本，不改排名 |
| KV 全档 FP16（kv_bytes=2） | B200-INT8 | top3 不变（KV 字节翻倍只降 n_max ~30%，B200 显存余量吸收） |
| workspace 0.5 / 5 GB | B200-INT8 | top3 不变（±4.5GB 不改变任何可行性判定） |

**top1 翻转条件**：仅当 p(INT4) ≥ p(INT8)（即 INT4 通过率不低于 INT8，与量化常识相反）时 B200-INT4 反超；电价/折旧/KV/工作区在合理范围内均不翻转。

## 来源清单

- 硬件字段（唯一数据源）：`experiments/stage-ablation/gpu-catalog/catalog-nvidia.json`、`catalog-amd-apple.json`（16 卡：model/vendor/vram_gb/vram_bw_tbps/tdp_w/price_usd/int8_tops/nvfp4_tops）。
- 公开公式：KV 字节 = 2·L·H_kv·d·bytes（标准 GQA KV 公式）；prefill FLOPs = 2P·tok + 4·L·d·q·(h+q/2)（Linear/FFN + QKᵀ/PV，因果掩码 1/2）；int8:fp16 算力 = 2:1（Ampere 起公开规格关系）；W4A16 推理口径（权重 4-bit 存储、FP16 Tensor Core 计算，公开工程实践）。
- 声明假设（非数据，全部标注）：27B 结构 46 层/16 KV 头/128 维（Gemma-2-27B 级，A2 建议）；p={FP16:0.8, INT8:0.8, INT4:0.6}（档间分化假设）；workspace 2GB；电价 $0.15/kWh；折旧 3 年（A1/A2 建议）；24/7 利用率；TDP 作功耗上界；KV 精度档映射（FP16 档 KV=FP16，INT8/INT4 档 KV=INT8，常见部署）。
- 咨询答案：`tasks/general-solve-t0/consult.md` Q1/A1（口径挑战）与 Q2/A2（结论证伪，Gemini），本修订逐条对应 A1+A2 指出的问题（上表 R1–R11）。

## 弱点声明（如实）

1. **p 分化假设是 top1 归属的关键**：top1=B200-INT8 依赖 p(INT4)=0.6 < p(INT8)=0.8。若实测 INT4 通过率 ≥ INT8，top1 让位 B200-INT4（成本差 21%，量级不变）。p 无任何目录/题面数据支撑，纯假设。
2. **A 结构分**：v3 已将 run-formulas 重构为 54 节点（根=3 正交因子分解 `c_pass = c_hour / (u * lambda_raw * G_pass)`），镜像参照树骨架（52 节点），变量命名采用通用语义族（`c_hour`/`lambda_raw`/`G_pass` 及其子变量）。judge-structure 需外部 gold tree（禁读），结构分由外部宣布。
3. **缺数据 21 条未参评**：MI300X（192GB/5.3TB/s/2600 INT8 TOPS）若获渠道价，n_max 预计 ~90–100，大概率进入前三（其规格介于 A100 与 B200 之间，价格未知是唯一变量）。V100/Apple 12+3 条同理。
4. **重试口径**：prefill 计 1 次（重试时新输入已缓存命中）。若重试重算 prefill，t_attempt +~0.07–0.97s（各卡不同），成本 +~20–30%（prefill 占比高的卡更敏感），排名基本不变（全局近似缩放）。
5. **TDP 上界口径**：decode 实际功耗 < TDP，对所有卡一致 → 排名不变，成本绝对值略偏高。
6. **27B 结构参数**（46 层/16 头/128 维）为声明假设：若实际 27B 模型 KV 头数不同（如 8 头），KV 字节减半，n_max 与可行性判定变化（显存更宽松），但成本量级与 top1 归属不变（B200 显存/带宽优势结构性）。

## 交付物清单（out/）

- `tree.json`（54 节点 N-0..N-6.3，v3 结构层修订：根=3 正交因子分解，镜像参照树骨架）/ `run-formulas.json`（与 tree 节点集+文本一致）/ `candidates.json`（48 条含推导链）/ `final-answer.md`（本文件）
- 计算脚本：`compute.py`（v2，数值层冻结）/ `sensitivity.py`（v2）/ `verify.py`（v2，自检 PASS：48/48 覆盖 + 12 可行行全链独立复算一致 + 21 缺数据理由与目录字段一致 + run-formulas/tree 节点集+文本一致 + top5 成本与 v2 完全一致）
