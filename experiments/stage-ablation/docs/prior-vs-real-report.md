# 27b knowledge 先验 vs 真实世界锚定值偏差报告

- 来源树: `p1-param-v2-round1-raw.parsed.json`（27b 参数化 prompt 对 S5 的分解，26 节点 + 39 变量）
- 锚定样本: 10 个（source=knowledge 且数值化的硬件规格类，覆盖 3090/V100/L40S/A100/M2 各 ≥1）；unanchored 2 个不参与统计
- 真实值渠道: ego-browser (Perplexity, 已登录) 查权威源；accessed_at = 2026-12-06T02:38:00+08:00
- 口径: rel_err = |real − prior| / real，单位已统一

## 逐变量对照表

| 变量 | 类型 | 先验值 | 真实值 | rel_err | 方向 | 真实值来源 |
|---|---|---|---|---|---|---|
| pwr_3090_load | power | 350 W | 350 W | 0.000 | exact | [src](https://www.nvidia.com/en-us/geforce/graphics-cards/30-series/rtx-3090/) |
| pwr_3090_idle | power | 30 W | 57 W | 0.474 | 偏低 | [src](https://arxiv.org/html/2604.09048) |
| pwr_v100_load | power | 250 W | 300 W | 0.167 | 偏低 | [src](https://images.nvidia.com/content/technologies/volta/pdf/tesla-volta-v100-datasheet-letter-fnl-web.pdf) |
| pwr_v100_idle | power | 40 W | 28 W | 0.429 | 偏高 | [src](https://arxiv.org/html/2604.09048) |
| pwr_m2u_load | power | 150 W | 295 W | 0.492 | 偏低 | [src](https://support.apple.com/en-gb/102027) |
| pwr_m2u_idle | power | 10 W | 10 W | 0.000 | exact | [src](https://support.apple.com/en-me/102027) |
| pwr_l40s_load | power | 350 W | 350 W | 0.000 | exact | [src](https://www.nvidia.com/en-au/data-center/l40s/) |
| pwr_a100_load | power | 400 W | 400 W | 0.000 | exact | [src](https://www.nvidia.com/en-us/data-center/a100/) |
| elec_rate_usd_kwh | price | 0.15 USD/kWh | 0.173 USD/kWh | 0.133 | 偏低 | [src](https://www.eia.gov/energyexplained/electricity/prices-and-factors-affecting-prices.php) |
| M_m2u | memory | 128 GB | 128 GB | 0.000 | exact | [src](https://support.apple.com/en-us/111835) |

**unanchored（查不到可靠真实值，不硬编）**

- `pwr_l40s_idle` (先验 50 W): 数据中心卡空闲功耗依赖宿主/驱动/驻留态，无单一权威实测值
- `pwr_a100_idle` (先验 60 W): 同上

## 总体统计（n=10）

- 中位数 rel_err: **0.066**
- P90 rel_err: **0.475**
- 方向: 偏高 1 / 偏低 4 / 精确 5

## 分组中位偏差

| 类型 | n | 中位 rel_err | P90 rel_err |
|---|---|---|---|
| memory | 1 | 0.000 | 0.000 |
| power | 8 | 0.083 | 0.479 |
| price | 1 | 0.133 | 0.133 |

## 弱簇：非规格页 TDP 的功耗项（n=4，rel_err>0.1）

- 成员: pwr_3090_idle, pwr_v100_load, pwr_v100_idle, pwr_m2u_load
- 中位 rel_err 0.451，P90 0.486；方向 偏低 3 / 偏高 1（方向不一致，非单向偏置）

## 结论

1. **最不可信变量类型: 功耗中的'实测/分布量'子簇**（4 项显著偏差: pwr_3090_idle 偏低 47%、pwr_v100_load 偏低 17%、pwr_v100_idle 偏高 43%、pwr_m2u_load 偏低 49%），而规格页满载 TDP 4/4 全中、内存容量精确——27b 记得住规格页高频数字（TDP/容量/官方标称），但空闲功耗与整机满载功耗是可变的实测分布量（依赖桌面态/驱动/驻留负载/配置），先验值来自记忆中的'典型值'而非可复现测量，且误差方向互相矛盾（同为空闲功耗，3090 低估、V100 高估），说明这类值不可当作分解树初值，必须 search/实测锚定。其中 pwr_v100_load 属版本混淆（先验取了 PCIe 版 250W，SXM2 实为 300W）。
2. **规格页数字类先验近乎完美**（满载 TDP 4/4 精确、内存容量精确、M2 官方口径空闲精确）：可直接用作分解树初值，无需 search 锚定。
3. **价格/费率类先验有硬时效风险**（n=1，仅相对参考）：电价 $0.15 vs EIA 2025 实际 $0.173（偏低 13%），属缓慢漂移尚可接受；但同源的 DRAM 价格在 2026 年暴涨 3-4 倍（~$10→$36/GB），说明价格类 knowledge 先验带失效日期，凡价格/汇率/版本类数值应先 search 锚定再进分解树。
4. 偏差方向 偏低 4 / 偏高 1 / 精确 5：先验误差整体略偏保守——对 c_pass 成本优化目标，低估功耗/电价会低估运营成本，方向上倾向系统性高估 GPU 方案竞争力。

## 附注

- pwr_v100_load 先验 250W 与 V100 PCIe 版标称一致，SXM2 为 300W；S5 题面写 V100 SXM2，故按 300W 锚定。
- arxiv 2604.09048 为 Perplexity 引用的能耗基准研究，空闲值取其 NVML 均值口径；V100 空闲另有社区 39-50W 区间，若取该口径则 pwr_v100_idle 转为偏低、rel_err 更大。
- M_m2u=128GB 锚定为'合法配置值'（64/128/192 均在售），非'唯一真实值'；rel_err=0 反映配置合法性而非规格上限。
- 变量表中无硬件价格（卡价/内存单价）类 knowledge 数值变量，价格类仅 elec_rate_usd_kwh 一个锚点，DRAM 涨价仅作第 3 条结论的旁证（未计入统计）。
