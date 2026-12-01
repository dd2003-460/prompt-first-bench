# Q3-v3 gold N-7 微架构规格核验（2026-12-01）

# origin: ai

## 目的
gold v3 新加的 N-7 微架构分支（Roofline/SM-TC/量化物理/多卡通信）里的 3090 规格数字
初稿凭记忆写、标 [待核验]。本文件是环外核验回执：ChatGPT + Gemini 双源交叉（ego-browser
已登录会话，session q3v3-spec-check），两源一致，引用 NVIDIA GA102 whitepaper / CUDA CC 表。

## 核验结果（双源一致）

| 规格 | 值 | 备注 |
|---|---|---|
| 架构 | GA102 (Ampere) | CC 8.6 |
| 显存 | 24GB GDDR6X | |
| 显存带宽 | 936 GB/s | N-7.1 用 |
| PCIe | 4.0 ×16，31.5 GB/s/向（理论） | NVIDIA 白皮书 64GB/s 是双向合计 |
| NVLink | **有**，Gen3，56.25 GB/s/向（112.5 双向） | **仅 2 卡桥接**；3090 Ti 起取消 |
| FP8 TC | 无 | CC 8.6 不支持 |
| BF16 TC | 71 TFLOPS dense（FP32 累加） | FP16/FP16 累加口径 142 |
| INT8 TC | **有**，284 TOPS dense | 实际性能受 kernel/dequant/scale 限制 |
| 27B BF16 权重 | 54 GB（50.29 GiB） | 若实际 27.8B 参数则 55.6GB |

## 修正的初稿错误（2 处实质 + 1 处精度）
1. **N-7.4「无 NVLink」错** → 3090 有 NVLink Gen3，但只支持 2 卡桥。4 卡拓扑里最多一对
   走 NVLink、其余走 PCIe——这反而是本题的考点（TP=4 通信折减比"全 PCIe"复杂）。
2. **N-7.3「无 INT8 TC 加速路径」错** → 3090 有 INT8 TC（284 TOPS dense），W8A8 有硬件
   加速路径；但实际收益受 kernel 实现限制，不能直接按峰值算。
3. N-7.2 TC 峰值口径补全（71 vs 142 取决于累加模式，论文口径用 71）。

## 对判分的影响
- 修正发生在 gold 卡片文字层（判分锚点 = 概念覆盖，不依赖这些具体数字），
  v3 已出的双臂分数（bare 0.87 / graph01 0.63）不需要重判。
- 若后续把 N-7 具体数字做成确定性判分项（de-bias 优先级①），以本表为准。

## 来源
- ChatGPT（chatgpt.com，已登录）：引 NVIDIA GA102 whitepaper Appendix A Table 9 + CUDA CC 表
- Gemini（gemini.google.com/app，已登录）：引 NVIDIA whitepaper + Wikipedia，两源数值一致
- 会话：ego-browser taskSpace "q3v3-spec-check"（p1=ChatGPT, p2=Gemini）
