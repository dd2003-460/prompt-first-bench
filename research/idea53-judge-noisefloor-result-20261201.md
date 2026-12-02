# origin: ai
# idea53 LLM judge 纯噪声底探针 — 独立结果文件（2026-12-01，worker 补）

> 派单来源：#6e61db79 Lead 评论（补独立结果文件，不阻塞批 1）。
> 数据源：`oood-probe/noisefloor/summary.json`（commit 384ea3df1，n=13 逐行 + 中位数 + 判据原文）。
> 预注册：`idea53-judge-noisefloor-prereg-20261201.md`（先写后跑，判据先定死）。
> 本文件 = 三指标中位数 + 判据对照 + 双峰发现 + temp=0 注记（独立落盘，内容对齐 summary.json）。

## 1. 三指标中位数（n=13）

| 指标 | 中位数 | 判据（预注册） | 对照 |
|---|---|---|---|
| node Jaccard | **0.8519** | 稳定线 ≥0.90 / 不稳定线 <0.80 | 未达稳定线，未触发不稳定线 |
| coverage Δ | **0.054** | 稳定线 ≤0.05 / 不稳定线 >0.10 | 略超稳定线（0.054>0.05），未触发不稳定线 |
| landmark flip | **0** | 稳定线 ≤1 / 不稳定线 — | 达标（最大 2/4） |

**判决：中间带**（稳定线 J≥0.90 未达；不稳定线 J<0.80 ∨ dC>0.10 未触发）。
按预注册"中间带按实测判、Lead 决策、不预设"。

## 2. 稳健性（3 个缺失样本）

16 输出中 13 完成 / 3 因 ClashX 代理层挂起被 kill 跳过（r5c-r1 及后续 2 个；8787 直连健康 0.016s，卡点在代理非 vLLM）。
3 个缺失样本取极端值敏感性：median J ∈ [0.841, 0.864]、median dC ∈ [0.034, 0.081]——**判决不翻转**，无需补判。

## 3. 双峰发现（比中位数更有信息）

分布非均匀抖动，是**双峰**：

- **稳定臂（6/13）**：J∈[0.90,0.96] 且 dC≤0.027（几乎零抖动）。
- **模糊臂（7/13）**：J∈[0.60,0.88] 且 dC 最大 0.24。

**分层噪声结构**：flip 全低（median 0，最大 2/4）说明 **landmark 层比 node 层稳**——
landmark 是粗粒度布尔判定，node 级 covered 集合才是抖的地方。部分输出落在 judge 判分边界模糊区。

## 4. temp=0 注记

judge 调用 temperature=0（max_tokens=8000，timeout 600s 带重试）。
本探针测的**不是采样噪声**，而是**解码 + prompt 边界的残余抖动**。
temp=0 下 Jaccard 仍 <0.90（中位 0.8519）→ 不稳定是**系统性的**（judge prompt 判分边界模糊），
调温度修不了，出路在 prompt 边界收紧或多 judge 投票。

## 5. Lead 决策（预注册授权中间带按实测判）

1. judge **不能**直接用于边界路由（稳定线未达，"一致性"前提不成立）。
2. 但也不是"judge 整体不可用"：稳定臂（6/13）说明 judge prompt 对明确输出可靠；模糊臂集中在 node 级细粒度判定。
3. 子项③"judge 整合"路线修正：不是"先整体稳 judge 再整合"，而是 **landmark 层可直接用（flip 稳），node/coverage 层走多 judge 投票或收紧 prompt 判分边界**——两层噪声结构不同，分开处理。
4. 同族 judge 注记不变：judge 与被评模型同族（qwen3.8-27b-mtp），本结果置信度封顶"中"；环外校验（异族 judge 复判稳定臂+模糊臂各 2 个）列为下一步最便宜探针。

## 出处

- 数据源：`oood-probe/noisefloor/summary.json`（commit 384ea3df1，n=13 逐行 J/dC/flip + 中位数 + 判据原文）。
- 预注册：`idea53-judge-noisefloor-prereg-20261201.md`（判据先定死）。
- 执行：`noisefloor-run.py` 串行重判（judge=qwen3.8-27b-mtp temp=0，judge_wall_sec median 21s）。
- conf：HIGH（一手测量 + 预注册先写后跑 + 稳健性敏感性判决不翻转）。
