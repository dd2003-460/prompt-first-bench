# 任务卡：T0 域信息库 5 MISS 补弹药（#64 第二步）

【执行前必读】
1. 本任务必须走 1-loop：先读 sop/arena-loop-pipeline.md + loop/prompt-first/00..04.5（本任务为信息搜集特例：无执行层，产出=外查落盘+交叉验证记录）
2. 每阶段产出落盘 loop-artifacts/stages/<N>/
3. 完成后 commit + push
4. 通道故障 → 报告 Lead 降级，不得静默跳过

> origin: ai · 2026-12-08 · 执行器：arena agent mode（ego-browser 通道）
> 背景：info-lib-inventory.md 清点 T0 域 spec 覆盖 25/29≈86%，5 个 MISS 需外查补落盘。
> 每个查询交付：数值+单位+来源 URL+conf（≥2 独立源为佳，单源标 ⚠️）。
> 落盘目标：本目录 research/spec-miss-fill-20261208.md（格式：每参数一节，值/单位/来源/conf/交叉验证记录）。

## 查询清单（5 项，均为 NVIDIA 官方 spec 可查）

1. **RTX PRO 4500 Blackwell 整卡 spec**：FP4 sparse TOPS（题卡承诺 1617）/ 显存带宽（896 GB/s）/ 显存容量（32GB GDDR7）/ TDP（200W）/ CUDA 核心数（10496）。重点：找 NVIDIA 官方页或 TechPowerUp 的完整 datasheet。
2. **Jetson Thor / T5000 120W 功耗档**：1820 TFLOPS @1386 MHz（INT8 sparse 口径确认）+ 整机功耗墙 130W。来源优先 NVIDIA DS-11945-001 或 TechPowerUp c4370（题卡引用过这两个源）。
3. **V100 16GB PCIe 变体**：总线位宽 3072 bit + 引脚速率 2.34 Gbit/s + SM 数（**关键：确认 16GB PCIe 版是 60 SM 还是 80 SM**——题卡 sm_count=80 疑似用了 32GB SXM2 口径，这是题卡勘误的依据）。
4. **V100 单价**：$2500/卡 的量级核验（T0 赢家结论对它敏感；给 2024-2026 二手/现货价区间即可，标价格波动性）。
5. **RTX PRO 5000 Blackwell**：FP4 sparse 2064 TOPS + 核心数 14080（库内只有 FP8 500 sparse TFLOPS 口径，精度口径要对齐）。

## 交付格式

markdown，每参数一节：
```
### <参数名>
值：<数值> <单位>
来源：<URL>（<站点名>）
交叉源：<URL2>（如有，标一致/不一致）
conf：high/med/low（单源=med 封顶）
```
末尾汇总表：5 项 × 命中/未命中/与题卡承诺一致/不一致。

## 约束

- 只报查到的，查不到标 MISS 不猜
- 数值与题卡承诺不一致时**明确指出**（不一致本身就是矛盾信号，不要调和）
- 全程 ≤20 min；单项查不到就跳过标 MISS，不恋战
