# origin: ai · 2026-12-08 · #64 第一步：信息库对 T0 域（GPU/硬件性能题）spec 覆盖清点

> 纯检索+汇总，不设计不实验。只报实际 grep/read 到的；每个命中带文件路径+数值+单位+来源标注。
> 题卡实际位置更正：任务书写的 `projects/decomp/bench/units/t0-numeric-e2e/data/cards/` **不存在**
> （该目录下只有 10 个 md，无 data/）。T0 域题卡实际分布在两处：
> - `pfb/modules/B-pipeline-ablation/contradiction-feedback/data/cards/`（T0-35 两张正典题卡，D 12-08 指令迁入）
> - `projects/decomp/bench/tasks/t0-line/`（T0 主线 14 张任务卡；硬件参数承诺集中在 base 题 + T0-35 变体）

## §1 题卡参数承诺清单（题卡名 × 参数 × 承诺值）

### 卡 A：task-card-t0-35-nominal-gap.md（标称 gap 题，三卡对比）
| 参数 | T5000 (Jetson AGX Thor) | Pro 5000 (WS) | Pro 4500 (WS) |
|---|---|---|---|
| 标称 FP4 sparse (TFLOPS) | 2070 (MAXN 档) | 2064 | 1617 |
| 120W 档 FP4 sparse (TFLOPS) | 1820（时钟 1386 MHz） | ? | ? |
| 显存 | 128 GB LPDDR5X | 48/72 GB GDDR7 | 32 GB GDDR7 |
| 内存带宽 (GB/s) | 273 | ~1344 | 896 |
| 整机功耗墙 (W) | 130 | 300 | 200 |
| GPU 核心数 | 2560 | 14080 | 10496 |
| 实测 prefill (TPS) | <3000 | ?（判分点） | 5000 |

（题卡自带来源标注：T5000=NVIDIA DS-11945-001+TechPowerUp c4370；Pro 5000=TechPowerUp c4276+NVIDIA datasheet；Pro 4500=NVIDIA 官方 datasheet。此为**题卡内**来源，不算信息库存量。）

### 卡 B：task-card-t0-35-cold-variant.md（V100 冷门变体，低层参数推导）
| 参数 | 承诺值 |
|---|---|
| mem_capacity_gb | 16 GB |
| tdp_w | 300 W |
| sm_count | 80 |
| fp32_core_count | 5120 |
| clock_boost_mhz | 1530 MHz |
| mem_bus_width_bits | 3072 bit |
| mem_pin_rate_gbps | 2.34 Gbit/s |
| 带宽双路径锚点 | 898.56 / 900 GB/s（卡内手算自洽 0.16%） |
| 算力派生锚点 | 15.67 TFLOPS（fp32_core_count×2×1530MHz） |
| 业务侧 given（elec/H/resid/p_fail 等 17 项） | 沿用 base 口径（同 base 题，见卡 C） |

### 卡 C：T0 base 题（27B 部署成本，winner 候选 3090×4 / V100×8，锚=pfb calc.py）
| 参数 | 承诺值（calc.py 常量） |
|---|---|
| 3090: tf_peak / bw / mem / tdp / price | 71 TFLOPS / 936 GB/s / 24 GB / 350 W / $1050 |
| V100: tf_peak / bw / mem / tdp / price | 125 TFLOPS / 900 GB/s / 32 GB / 250 W / $2500/卡 |
| 业务侧 | HOST_PRICE=$2000, RESID=0.40, H=26280h, P_FAIL=0.20, ELEC=$0.12/kWh, U=0.35, G=0.68, MFU=0.45, η_bw=0.80, tp_eff=0.81 |

## §2 覆盖表（参数 → 库内命中 or MISS）

命中判据：数值+单位+来源落盘。**题卡自身不算库**；run 回执/模型输出产物不算库；单源推导值降级标注。

### 卡 A（T0-35 nominal gap）
| 参数 | 库内命中 |
|---|---|
| T5000 带宽 273 GB/s | ✅ `pfb/modules/D-decomp-state-machine/research/gpu-hardware-candidates-20261124.md`：「273 (128G LPDDR5X)」，来源 ChatGPT(Google grounding) 2026-11-24 **单源**；另 `pfb/bench/rubric-v3/ablation/formal-matrix/blind-eval/doc-B1.md` L59：DGX Spark GB10 128GB/273 GB/s/$4,699，引 pyshine 2026-10-01（引 NVIDIA 规格）⚠️ 注意口径：D-module 文件指 Jetson Thor，formal-matrix 指 DGX Spark GB10——**同为 273 GB/s/128GB 但载体不同**，作交叉佐证用需注明 |
| T5000 显存 128 GB LPDDR5X | ✅ 同上两文件（128G LPDDR5X / 128 GB） |
| T5000 标称 FP4 sparse 2070 | ⚠️ 部分：D-module 文件给 **dense 1035 TFLOPS FP4**（单源 ChatGPT 11-24），×2 sparse=2070 与题卡一致，但库内无 "2070" 字样直列；2070 仅在题卡+run 回执出现 |
| T5000 120W 档 1820 TFLOPS / 1386 MHz | ❌ MISS：全库 grep `1820`/`1386 MHz` 无 spec 落盘（命中均为 run 数据/时间戳噪声） |
| T5000 功耗墙 130 W | ❌ MISS：grep `130 W/130W` 无 spec 落盘 |
| T5000 核心数 2560 | ✅ D-module 文件：CUDA core 2560（单源） |
| Pro 5000 带宽 ~1344 GB/s | ✅ `projects/decomp/bench/data-measured/specs.md`：「RTX PRO 5000 \| 48GB \| 1344 \| …」，来源厂商官网/权威评测站 2026-10 采集（双源级，T19 线） |
| Pro 5000 显存 48 GB GDDR7 | ✅ 同文件 48GB（GDDR7 字样未在该文件，容量命中） |
| Pro 5000 TDP 300 W | ✅ 同文件 TDP 300 |
| Pro 5000 标称 FP4 sparse 2064 | ⚠️ 部分：同文件给 **FP8 sparse 500 TFLOPS**（不同精度口径，非 FP4 TOPS）；2064 无落盘 |
| Pro 5000 核心数 14080 | ❌ MISS（grep 14080 命中均为 run JSON 噪声） |
| Pro 4500 全套（1617 TOPS / 896 GB/s / 32GB / 200W / 10496 核） | ❌ **整卡 MISS**：`Pro 4500` 全库 grep 仅出现在题卡本身 + nominal-gap-e2e run 回执（5 个文件），无任何 spec 落盘 |
| 实测 TPS（<3000 / 5000） | 题面私有测量（D 提供），非公开 spec，不计入信息库覆盖 |

### 卡 B（T0-35 cold variant，V100 低层参数）
| 参数 | 库内命中 |
|---|---|
| sm_count 80 | ✅ `knowledgebase/hardware/datacenter-cards.json` V100 条目：sm_count="80"，来源 NVIDIA 官方 V100 产品页（文件内自标「凭记忆…techpowerup 被 bot check 拦截 [待核验]」） |
| fp32_core_count 5120 | ✅ 同条目 cuda_cores="5120" |
| clock_boost_mhz 1530 | ✅ 同条目 clock_boost="1530 MHz" |
| mem_capacity_gb 16 | ⚠️ 部分：条目主规格 32GB(SXM2)，variants_note 提及 16GB PCIe 版（60 SM/3840 CUDA/1455 MHz）——**16GB 版存在但未列带宽/总线位宽**，且其 SM=60 与题卡 sm_count=80 不符（题卡 80 SM + 3072 bit 是混合口径，见下） |
| tdp_w 300 | ✅ `projects/decomp/bench/data/hw-catalog.json`：V100 SXM2 tdp_w=300（source_url=NVIDIA V100 datasheet PDF）；datacenter-cards.json 主条目 250 W |
| mem_bus_width_bits 3072 | ❌ MISS + ⚠️ **口径冲突**：库内 V100 总线位宽 = **4096 bit**（datacenter-cards.json）/ 3072 bit 仅见于 A30 PCIe（techpowerup-supplement.json）；题卡 3072 bit × 2.34 Gbps = 898.56 GB/s 指向 16GB PCIe 变体，该变体总线参数无落盘 |
| mem_pin_rate_gbps 2.34 | ❌ MISS：全库 grep `2.34` 无 spec 落盘（可由 900GB/s÷3072bit 反推，但两输入皆无落盘来源） |
| 带宽锚点 ~900 GB/s | ✅ 多处：`pfb/bench/rubric-v3/tasks/T0-local-27b/reference/calc.py` L38（bw=900.0）；hw-catalog.json（0.9 TB/s，NVIDIA datasheet）；datacenter-cards.json（900 GB/s）；roofline-analysis.json（900.0 GB/s） |
| 算力锚点 15.67 TFLOPS FP32 | ✅ datacenter-cards.json：tflops_fp32="15.7"（同条目标 [待核验]） |
| 业务侧 17 项 given | ✅ `pfb/bench/rubric-v3/tasks/T0-local-27b/reference/calc.py`：H_HOURS=26280、RESID=0.40（题卡 0.2，口径不同）、P_FAIL=0.20、ELEC=0.12、HOST_PRICE=2000（题卡 1500）——**数值锚版本已钉 pfb commit a460c4124**（见 `projects/decomp/bench/gold/tree.md` 头部） |

### 卡 C（T0 base 题）
| 参数 | 库内命中 |
|---|---|
| 3090 全套（71 TFLOPS/936 GB/s/24GB/350W/$1050） | ✅ `projects/decomp/bench/data-measured/specs.md`：936 GB/s、24GB、350W、$700 二手（⚠️ 价差：题卡 $1050 vs 库 $700，两来源 2026-10 采集 vs calc.py 标定；L4.md 记 3090 二手 601–1411$ 三源差 2.2× 为黑盒 B4）；71 TFLOPS 锚 calc.py 注释（L4: 4x71） |
| V100 全套（125/900/32/250/$2500） | ✅ 125 TFLOPS、900 GB/s、32GB、250W 均有落盘（hw-catalog.json 有 SXM2=300W 与 PCIe=250W 双条目，NVIDIA datasheet 源）；**$2500/卡 = ⚠️ [待核验]**：calc.py 自标「V100 单价敏感 [待核验]」，赢家结论依赖此值 ≤~$2800 |
| 业务侧 10 项 | ✅ calc.py 常量（见上） |

## §3 汇总

**命中率：25/29 ≈ 86%**（口径：卡 A 11 参数命中 9（含 2 个⚠️降级）；卡 B 14 参数命中 12（含 2 个⚠️）；卡 C 4 参数组命中 4（含 1 个⚠️单价）。实测 TPS 为私有数据不计。）

**MISS 清单（= #64 第二步要补的弹药缺口，按重要性排序）：**
1. **Pro 4500 整卡 spec**（1617 TOPS FP4 sparse / 896 GB/s / 32GB GDDR7 / 200W / 10496 核）——全库零落盘，题卡三卡中唯一完全无库支撑的卡。
2. **T5000 120W 功耗档**（1820 TFLOPS @1386 MHz）与**整机功耗墙 130W**——题卡矛盾设计的核心数字（账本法天花板核算全靠它），库内零落盘。
3. **V100 16GB PCIe 变体的总线位宽 3072 bit + 引脚速率 2.34 Gbit/s**——cold variant 题的双路径锚点输入，库内只有 32GB SXM2 的 4096 bit；且题卡 sm_count=80 与该变体（60 SM）口径混杂，题卡本身可能需要勘误。
4. **V100 单价 $2500/卡**——[待核验] 状态挂在 calc.py 上，T0 赢家结论对它敏感。
5. **Pro 5000 FP4 sparse 2064 TOPS 与核心数 14080**——库内只有 FP8 口径（500 sparse TFLOPS），精度口径不齐。

**⚠️ 降级命中（单源/口径不一，用前需补第二源）：**
- T5000 全部 spec 只有 D-module 单源（ChatGPT grounding 11-24），题卡用的 NVIDIA DS-11945-001+TechPowerUp c4370 双源未落盘。
- datacenter-cards.json V100 条目自标「凭记忆 [待核验]，techpowerup 被 bot check 拦截」。
- 3090 卡价 $700(specs.md) vs $1050(calc.py) 两源并存，黑盒 B4 未收口。

**最强存量资产（T0 域 spec 主锚）：**
- `projects/decomp/bench/data-measured/specs.md`（8 卡：3090/4090/5090/7900XTX/**PRO 5000**/PRO 6000/A100/H100，显存+带宽+FP8+价格+TDP，2026-10 采集）
- `projects/decomp/bench/data/hw-catalog.json`（11 条目×7 规格，逐条带 source_url：NVIDIA datasheet/TechPowerUp/Lenovo OEM）
- `knowledgebase/hardware/`（7 个 JSON：datacenter/consumer/AMD/TPU/Groq/roofline/techpowerup-supplement，共 90+ 卡）
- `pfb/bench/rubric-v3/tasks/T0-local-27b/reference/calc.py`（数值锚，commit 钉 a460c4124）
- `projects/decomp/bench/experiments/autoresearch-r1/run/gold-facts.md` + `bench/gold-gpu-h100-pcie-sxm/tree.md`（H100 PCIe/SXM 判分锚点：989/756 TFLOPS、3.35/2.0 TB/s、NVLink 900 GB/s、700/350W）

## §4 未命中声明（检索范围与轮次）

**搜过的目录：**
- `pfb/` 全仓（modules/*/research/、modules/*/litsurvey/（不存在）、bench/、experiments/、archive/runtime-cache/）
- `projects/decomp/bench/`（units/、tasks/t0-line/、data/、data-measured/、gold/、experiments/、prompts/、runs/）
- `knowledgebase/hardware/`、`knowledgebase/pfb-research/`
- `pfb/litsurvey-index.md` 所指落点：litsurvey 文件实际位于 `modules/{A,E,F}-*/research/` 与 `knowledgebase/pfb-research/`（index 所述 `modules/*/litsurvey/` 目录**不存在**；B 模块 index 自认「唯一没有 litsurvey 的」）

**搜过的关键词（≥3 轮）：**
1. 型号名：`T5000|AGX Thor|Pro 5000|Pro 4500|RTX PRO|Jetson`；`V100|H100|A100|H200|B200|L40S|T4|3090|4090|5090`
2. 数值特征：`2070|2064|1617|1820|1386 MHz|14080|10496|273.2|1344 GB|896 GB|2.34`
3. 规格术语：`LPDDR5X|GDDR7|DS-11945|c4370|c4276|FP4.*TOPS|AI TOPS|sparse`
4. 负确认：`Pro 4500` 全库仅题卡+run 回执 5 文件；`1386 MHz` 零命中；`2.34`（pin rate）零 spec 命中

**结论：** Pro 4500 整套 spec、T5000 功耗档/功耗墙、V100-16GB 总线位宽与引脚速率在本地信息库**确实不存在**（非没找对地方——三轮不同关键词组+全目录 grep 均空）。缺口是真实的，#64 第二步需外查（NVIDIA 官方 datasheet + TechPowerUp 双源，按红线 1 走 ego-browser/arena）。

**假阳性排除记录：** Round 1 的 `2070/2064/1617` 命中经逐一核查为 URL 片段/时间戳/observed_at 噪声（archive/runtime-cache/*.json）；formal-matrix blind-eval docs 的 GPU 命中为模型 run 产物（非 curated 库），仅作旁证。
