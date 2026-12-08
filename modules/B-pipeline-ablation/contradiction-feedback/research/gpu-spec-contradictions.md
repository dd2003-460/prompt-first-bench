# T0 域 GPU spec 矛盾裁决记录

> origin: ai · 2026-12-08 · 矛盾驱动反馈系统 goal 首条裁决
> 上游：research/spec-miss-fill-20261208.md（arena 外查 5/5 命中）+ info-lib-inventory.md（清点 25/29）
> 独立核验（Lead 侧，非 arena）：TechPowerUp c2957 页亲自 curl → 4096 bit / 5120 CUDA / 876 MHz 三值确认；Wikipedia Tesla Microarchitecture 实抓 GV100-895 80 SM/4096-bit；乘积守恒用 python 复算（见 §6）。
> 裁决依据：contradiction-sop.md §5（假矛盾分类学 + 真矛盾四判据）。

## 裁决总表

| # | 量（完整身份） | 题卡承诺 | 独立核验真值 | 判决 | 驱动动作 |
|---|---|---|---|---|---|
| 1 | Thor 120W 档 FP4 sparse TFLOPS @1386MHz | 1820（已标 FP4 sparse） | 1820 FP4 sparse（NVIDIA DS-11945-001 + TPUP c4370） | **假矛盾（arena 误报）** | 无——题卡口径本就正确，arena 误判"暗示 INT8" |
| 2 | V100 16GB PCIe 总线位宽 | 3072 bit | 4096 bit（TPUP c2957 + Wikipedia + NVIDIA PB-08744，3 源 high） | **真矛盾（题卡表述错）** | 题卡勘误：3072 非任何 V100 变体真值，系凑 900 GB/s 锚点的合成值 |
| 3 | V100 16GB PCIe 单引脚速率 | 2.34 Gbit/s | 876 MHz DDR = 1.752 Gbit/s eff（同上 3 源） | **真矛盾（题卡表述错）** | 同 #2——2.34 = 900e9/384 反推凑值，非真值 |
| 4 | V100 单价（base 题 32GB SXM2 口径） | $2500/卡 | 二手 $250–600（InsiderLLM/eBay/GPUPoet，消费级流通口径） | **口径差异 + 缺一手来源** | 维持 [待核验]：数据中心 SXM2 假设值 vs 消费级二手，口径不同；补二手区间参考，赢家敏感性保留 |
| 5 | V100 16GB PCIe SM 数 | 80 | 80 SM（TPUP c2957 + Wikipedia GV100-895-A1 + ITCreations，3 源 high） | **题卡正确，库错** | 库勘误：datacenter-cards.json variants_note 的 60 SM 是库错误，撤销旧"误用 SXM2"怀疑 |

## 核心发现：乘积守恒盲区（矛盾驱动分解的下一层）

**宏观量闭合 ≠ 微观因子正确。** 这是本轮矛盾暴露的关键结构，冗余锚定（双路径）抓不到它：

```
量：V100 峰值带宽 bw_peak（B/s）
路径A 题卡物理:  3072 bit × 2.34 Gbit/s ÷ 8        = 898.56 GB/s
路径C 真实物理:  4096 bit × 1.752 Gbit/s ÷ 8       = 897.02 GB/s
路径B 实测锚点:  18e9 byte ÷ 0.020 s                = 900.00 GB/s
三路径极差 = 0.33%  →  宏观量无矛盾（检测器判 clean）
```

但构成路径 A 的两个**底层因子各自错配**：
- 位宽：题卡 3072 vs 真实 4096 → 差 25.0%
- 引脚：题卡 2.34 vs 真实 1.752 Gbit/s → 差 33.6%
- 乘积守恒：3072×2.34 = 7188.48 vs 4096×1.752 = 7176.19 → 只差 0.17%

**机理**：题卡作者先定 900 GB/s 宏观锚点，选 3072 bit 位宽（误用 Titan V 值），反推 2.34 Gbit/s 凑双路径自洽。乘积守恒让宏观带宽三路径全闭合，检测器判 clean——但底层因子是合成值，非真实 spec。

**对冗余锚定的启示**（驱动分解节点，暂不实现）：
- 冗余锚定（双路径验宏观量）能抓**单位错**（两路差量级），抓不到**因子错配但乘积守恒**（两路都对得上宏观值）。
- 要抓这一层，需要**因子级冗余**：对位宽/引脚各自独立锚定（如位宽走 die 尺寸/封装规格、引脚走显存颗粒型号），而非只锚它们的乘积。
- 登记为驱动分解节点 `bw_factor_redundancy`：宏观闭合的矛盾 → 残差在因子层 → 下一层分解="给因子各自找独立锚点"。

## 机器可读状态块（jq 可查 · A schema 状态机落地）

```json
{
  "observed_at": "2026-12-08T16:25:57+08:00",
  "ref": "research/gpu-spec-contradictions.md",
  "nodes": [
    {"id": "V100-16GB-PCIe.bus_width_bits", "contradiction_status": "resolved", "verdict": "真矛盾(题卡合成值)", "resolution": "勘误落盘(题卡标注+本记录)", "contradiction_resolved_at": "2026-12-08T16:25:57+08:00"},
    {"id": "V100-16GB-PCIe.mem_pin_rate_gbps", "contradiction_status": "resolved", "verdict": "真矛盾(题卡合成值)", "resolution": "勘误落盘(题卡标注+本记录)", "contradiction_resolved_at": "2026-12-08T16:25:57+08:00"},
    {"id": "V100-16GB-PCIe.sm_count", "contradiction_status": "resolved", "verdict": "题卡正确/库错(60SM)", "resolution": "库勘误(datacenter-cards.json variants_note)", "contradiction_resolved_at": "2026-12-08T16:25:57+08:00"},
    {"id": "V100.price_usd", "contradiction_status": "contradicting", "verdict": "口径差异+缺一手来源(数据中心SXM2 vs 消费级二手)", "resolution": null, "note": "维持[待核验], 需NVIDIA企业渠道报价"},
    {"id": "Thor-120W.FP4sparse_TFLOPS", "contradiction_status": "resolved", "verdict": "假矛盾(arena误报, 题卡口径本就正确)", "resolution": "无动作(撤销arena第①条)", "contradiction_resolved_at": "2026-12-08T16:25:57+08:00"},
    {"id": "V100.bw_peak.factor_redundancy", "contradiction_status": "contradicting", "verdict": "乘积守恒盲区(宏观闭合但因子错配25%/34%)", "resolution": null, "note": "驱动分解节点: 因子级冗余锚点设计(未实现)"}
  ]
}
```

状态机：unsplit→contradicting→resolved（schema: decomp bench/contradiction-status-schema.md）。
上表 6 节点：4 resolved + 2 contradicting（V100 单价待企业渠道报价；因子级冗余锚点待设计）。

## 独立性声明

- 真值路径（V100 16GB PCIe）：TechPowerUp c2957（Lead 亲自 curl）+ Wikipedia Tesla Microarchitecture（Lead 实抓）+ NVIDIA PB-08744（arena 引）= 3 独立源，high conf。
- 题卡路径：data/cards/task-card-t0-35-cold-variant.md（我们自己的承诺，最易被自己骗的一条）。
- 独立性判据：不同组织（NVIDIA/TPUP/Wikipedia）+ 不同采集时间，符合 SOP §2。

## 已知边界

- #4 单价：消费级二手区间 ≠ 数据中心 SXM2 采购价，两口径无法直接比，$2500 仍 [待核验]（需 NVIDIA 企业渠道报价或历史采购记录）。
- 乘积守恒盲区：因子级冗余锚点的设计未实现（登记为驱动分解节点，非本轮范围）。
- 本裁决未做 arena 交叉核验（单轮 Lead 裁决，conf 封顶 med；关键数值 4096/80/1.752 有 3 源锚定，这部分 high）。
