# T0 域信息库 5 MISS 补弹药 — arena 外查结果

> origin: ai · 2026-12-08 · 执行器：arena agent mode（ego-browser 通道，会话 `spec-miss-fill-20261208-r1`，已 finish）
> arena 会话：https://arena.ai/agent/01a254b1-38d8-7993-be0e-abc77de6b075
> 任务书：../tasks/spec-miss-fill-20261208.md
> 独立抽检（Lead 侧，非 arena）：NVIDIA RTX PRO 4500 datasheet PDF `curl -I` → 200；TechPowerUp c2957 页面实抓 HTML 含 `HBM2, 876 MHz, 4096 bit`（静态抓取仅 meta 行，正文 JS 渲染）；Wikipedia Tesla V100 词条表格实抓含 `GV100-895-A1 … 5120:320:128:640:0 (80) … HBM2 4096 16 or 32 1750 900`（80 SM / 5120 CUDA / 4096-bit / 1750 MHz / 900 GB/s，与 arena 结论一致）；NVIDIA DS-11945-001 302→200。

---

## 1. RTX PRO 4500 Blackwell 整卡 spec

### 1-1 FP4 sparse TOPS
值：1617 AI TOPS（Effective FP4 TOPS with sparsity，官方脚注 2）
来源：https://www.nvidia.com/content/dam/en-zz/Solutions/data-center/rtx-pro-4500-blackwell/workstation-datasheet-blackwell-rtx-pro-4500-we-nvidia-us-5108623-web.pdf （NVIDIA 官方 Workstation Edition Datasheet）
交叉源：https://lenovopress.lenovo.com/lp2443.pdf （Lenovo Press，一致 1617）；https://www.pny.com/file%20library/company/support/product%20brochures/nvidia%20rtx/english/nvidia-rtx-pro-4500-blackwell.pdf （PNY，一致 1617）；https://www.leadtek.com/eng/products/workstation_graphics(2)/nvidia_rtx_pro_4500_blackwell(51031)/detail （Leadtek，**不一致：标 1687 AI TOPS**）
conf：high
与题卡承诺：一致（1617）⚠️ 但 Leadtek 一家标 1687，矛盾信号未调和

### 1-2 显存带宽
值：896 GB/s（Workstation Edition）
来源：同上 NVIDIA 官方 Datasheet
交叉源：PNY（一致 896 GB/s）；https://www.techpowerup.com/347466/nvidia-launches-rtx-pro-4500-blackwell-server-edition-gpu （TechPowerUp，**不一致说明：Server Edition 为 800 GB/s，属不同 SKU**）
conf：high
与题卡承诺：一致（896 GB/s，Workstation 口径）

### 1-3 显存容量
值：32 GB GDDR7 with ECC
来源：同上 NVIDIA 官方 Datasheet
交叉源：Lenovo Press（一致 32 GB GDDR7）
conf：high
与题卡承诺：一致（32GB GDDR7）

### 1-4 TDP
值：200 W Total Board Power（Workstation Edition）
来源：同上 NVIDIA 官方 Datasheet
交叉源：Lenovo Press（一致 200 W）；TechPowerUp（**不一致说明：Server Edition 165 W，不同 SKU**）
conf：high
与题卡承诺：一致（200W，Workstation 口径）

### 1-5 CUDA 核心数
值：10496
来源：同上 NVIDIA 官方 Datasheet
交叉源：Lenovo Press（一致 10496）
conf：high
与题卡承诺：一致（10496）

**小结**：题卡 5 个子值全部命中且一致（Workstation Edition 口径）。注意 Server Edition 是另一 SKU（800 GB/s / 165W），题卡若混用会出错。

---

## 2. Jetson Thor / T5000 120W 功耗档

### 2-1 算力与频率（口径确认）
值：1820 TFLOPS **FP4 Sparse** @ 1386 MHz（1.386 GHz）；同档 FP8 Sparse 910 TFLOPS、FP4 Dense 910 TFLOPS
来源：https://developer.nvidia.com/downloads/assets/embedded/secure/jetson/thor/docs/jetson-thor-series-modules-datasheet_ds-11945-001.pdf （NVIDIA DS-11945-001 v1.5）
交叉源：https://www.techpowerup.com/gpu-specs/jetson-t5000.c4370 （TechPowerUp，频率 1386 MHz / TDP 120W 一致；其 FP4 1032.2 TFLOPS 为 dense 口径，与 1820 sparse 属口径差异非矛盾）
conf：high
与题卡承诺：**数值一致（1820 @1386 MHz）但口径不一致** —— 1820 是 **FP4 sparse** 口径，**不是题卡暗示的 INT8 sparse**。按官方脚注「FP8 TFLOPs ≈ INT8 TOPs」，INT8 sparse 等价值 = 910 TOPS。⚠️ 题卡若按 INT8 sparse 记 1820 则口径错。

### 2-2 整机功耗墙
值：130 W Maximum Total Module Power（TMP）；120W 为默认功耗模式，超 130W 降频
来源：同上 NVIDIA DS-11945-001 v1.5
交叉源：https://developer.nvidia.com/blog/introducing-nvidia-jetson-thor-the-ultimate-platform-for-physical-ai/ （NVIDIA 官方博客，一致 40–130W envelope）
conf：high
与题卡承诺：一致（130W）

---

## 3. V100 16GB PCIe 变体

### 3-1 总线位宽
值：**4096 bit**（HBM2）
来源：https://www.techpowerup.com/gpu-specs/tesla-v100-pcie-16-gb.c2957 （TechPowerUp）
交叉源：https://www.nvidia.cn/content/dam/en-zz/Solutions/Data-Center/tesla-product-literature/Tesla-V100-PCIe-Product-Brief.pdf （NVIDIA PB-08744，一致 4096-bit）；Wikipedia Tesla V100 词条（Lead 独立实抓，一致 4096）
conf：high
与题卡承诺：**不一致 —— 题卡 3072 bit 有误**。3072-bit 是 Titan V 12GB（GDDR5）的位宽，非 V100 PCIe 16GB。⚠️ 题卡勘误依据之一。

### 3-2 引脚速率
值：876 MHz（DDR → 1752 Mbps effective；对应带宽 ~900 GB/s）
来源：https://www.techpowerup.com/gpu-specs/tesla-v100-pcie-16-gb.c2957 （TechPowerUp，876 MHz / 1752 Mbps effective）
交叉源：NVIDIA PB-08744（一致 877 MHz）；Wikipedia（Lead 独立实抓，1750 MHz 等效 / 900 GB/s，一致）
conf：high
与题卡承诺：**不一致 —— 题卡 2.34 Gbit/s 无任何来源支持**（2.34 Gbps 更接近 GDDR5 时代的引脚速率口径，HBM2 876 MHz DDR 实际有效 1752 Mbps）。⚠️ 题卡勘误依据之二。

### 3-3 SM 数量（关键项）
值：**80 SM**（5120 CUDA cores ÷ 64/SM）
来源：https://www.techpowerup.com/gpu-specs/tesla-v100-pcie-16-gb.c2957 （TechPowerUp，SM Count 80）
交叉源：https://www.itcreations.com/nvidia-gpu/nvidia-tesla-v100-16gb-gpu （ITCreations，一致 80）；Wikipedia（Lead 独立实抓，GV100-895-A1 5120:320:128:640:0 **(80)**，一致）
conf：high
与题卡承诺：**一致 —— 16GB PCIe 版就是 80 SM，题卡 sm_count=80 没错**。注意：32GB SXM2 也是 80 SM，两者 SM 数相同，差异在时钟/功耗（250W vs 300W）。⚠️ 题卡「sm_count=80 疑似误用 32GB SXM2 口径」的怀疑**不成立**：80 SM 是 16GB PCIe 的真实值，勘误依据应撤销。

**小结**：3 个子值中 2 个与题卡不符（位宽 4096≠3072、引脚速率 1752Mbps≠2.34Gbit/s），1 个反而证实题卡正确（80 SM）。

---

## 4. V100 单价

### 4-1 量级核验
值：2024–2026 二手现货约 **$250–600/卡**（eBay US 已售 $250–335 中位 ~$300；实时挂牌 $333 起、均价 ~$591；2024 Q2 refurb $420–780）
来源：https://insiderllm.com/guides/used-server-gpus-local-ai/ （InsiderLLM，eBay US 已售数据）
交叉源：https://gpupoet.com/gpu/shop/nvidia-tesla-v100-16gb （GPU Poet，一致 $333 起均价 $591）；https://www.ebay.com/itm/801011316055 （eBay 实时挂牌 $289.99，一致）
conf：high（价格类天然波动，区间而非点值）
与题卡承诺：**不一致 —— 题卡 $2500/卡 约为当前二手价的 8 倍**。波动性高：PCIe vs SXM2、tested/untested、地区、成色差异大；2017–2018 新卡价 $8000–10000 不可作现价参考。⚠️ T0 赢家结论若对 $2500 敏感，需重估。

---

## 5. RTX PRO 5000 Blackwell

### 5-1 FP4 sparse TOPS
值：2064 AI TOPS（Effective FP4 TOPS with sparsity）
来源：https://www.nvidia.com/en-us/products/workstations/professional-desktop-gpus/rtx-pro-5000/ （NVIDIA 官方产品页）
交叉源：https://www.nvidia.com/content/dam/en-zz/Solutions/products/workstations/professional-desktop-gpus/rtx-pro-5000-blackwell/workstation-datasheet-blackwell-rtx-pro-5000-gtc25-spring-nvidia-3658700.pdf （NVIDIA 官方 Datasheet，一致 2064）；https://portwell.com/pdf/edge-ai-gpu/NVIDIA%20RTX%20GPU%20Cards.pdf （Portwell 选型指南，一致 2064）
conf：high
与题卡承诺：一致（2064）

### 5-2 CUDA 核心数
值：14080
来源：同上 NVIDIA 官方 Datasheet
交叉源：Portwell 选型指南（一致 14080）
conf：high
与题卡承诺：一致（14080）

**小结**：库内原只有 FP8 500 sparse TFLOPS 口径，本次补齐 FP4 sparse 2064 TOPS 口径，与题卡一致。

---

## 汇总表

| # | 项目 | 命中 | 与题卡承诺 |
|---|------|------|-----------|
| 1 | RTX PRO 4500 整卡 spec（5 子值） | ✅ 5/5 | 一致（⚠️ Leadtek 单源标 1687≠1617；Server Edition 为不同 SKU 800GB/s/165W） |
| 2 | Jetson Thor T5000 120W | ✅ 2/2 | **部分不一致：1820 是 FP4 sparse 非 INT8 sparse（INT8 sparse=910 TOPS）；130W 一致** |
| 3 | V100 16GB PCIe（3 子值） | ✅ 3/3 | **不一致：4096 bit≠3072；1752 Mbps≠2.34 Gbit/s；80 SM 证实题卡正确（非 60）** |
| 4 | V100 单价 | ✅ | **不一致：现价 $250–600，题卡 $2500 高估 ~8 倍** |
| 5 | RTX PRO 5000（2 子值） | ✅ 2/2 | 一致（2064 TOPS / 14080） |

**5/5 全命中，0 MISS。与题卡承诺的 4 处不一致（矛盾信号，未调和）：**
1. Jetson Thor 1820 口径 = FP4 sparse，非题卡暗示的 INT8 sparse（INT8 sparse = 910 TOPS）
2. V100 16GB PCIe 总线位宽 = 4096 bit，非题卡的 3072 bit（3072 属 Titan V）
3. V100 16GB PCIe 引脚速率 = 876 MHz DDR / 1752 Mbps eff，非题卡的 2.34 Gbit/s（无来源支持）
4. V100 单价 = $250–600（2024–2026 二手），非题卡的 $2500（高估 ~8 倍）

**另有一处题卡怀疑被推翻：** 「V100 16GB PCIe sm_count=80 疑似误用 32GB SXM2 口径」不成立 —— 80 SM 就是 16GB PCIe 的真实值（32GB SXM2 同为 80 SM），该勘误依据应撤销。
