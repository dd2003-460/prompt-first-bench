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

## §2 第二轮核验（2026-12-01，N-7 过程级重写）

D 指令：N-7 要具体到 decode 过程、L2/L1 cache 运算了什么、FFN vs attention、CUDA/SM/TC 效率。

**双源核验（ChatGPT + Gemini，ego-browser session q3v3-n7-microarch-verify，均引 GA102 whitepaper v2.1）**：
| 项 | 值 | 双源一致 |
|---|---|---|
| L2 cache | 6MB（6144KB，12 控制器×512KB） | ✓ |
| SM 数 | 82（GA102 完整 84 屏蔽 2） | ✓ |
| TC | 每 SM 4 个第 3 代，全卡 328 | ✓ |
| BF16 TC 峰值 | 71 TFLOPS dense（FP32 累加，消费卡固件半速限制） | ✓ |
| 显存带宽 | 936GB/s | ✓ |
| decode GEMV 算术强度 | ≈1 FLOP/byte（BF16 权重） | ✓ |
| Roofline 拐点 | 71/936 ≈ 76 FLOP/byte | ✓ |
| M=1 有效算力 | ≈0.94 TFLOPS ≈ 峰值 1.3%（kernel 相关，非固定值） | ✓ |
| mma.sync 对齐 | m16n8k16 → M=1 补零浪费 87.5–93.75% | ✓ |
| KV 公式 | 2×n_kv×d_head×2B/token/层 | ✓ |

**模型结构一手数据（非 LLM，本地 config.json）**：
Qwen3.8-27B（服务器 /home/server/models/Qwen3.8-27B-INT8-W8A16-MTP/config.json）：
hidden 5120 / 64 层 / 24 Q heads / 4 KV heads（GQA 6:1）/ head_dim 256 / intermediate 17408 / vocab 248320。
→ KV = 2×4×256×2B = 4KB/token/层 × 64 = **256KB/token**（BF16）。
初稿假设 4096/40 层/128 → 80KB/token，**已按一手数据修正为 256KB**。

**落点**：tree.md N-7.1/N-7.2/N-7.3 按此重写（decode 双流分解 + L2 驻留判断 + prefill/decode 两相分离 + 量化改算术强度不改 TC 路径）。

## §3 N-5.2 投机解码加速比（2026-12-01 追加）

**问题**: 原卡"27B 自投机通常 1.3–1.8×"未标并发条件。双源核验加速比随 batch size 的变化。

| 项 | ChatGPT (p1) | Gemini (p2) | 一致性 |
|---|---|---|---|
| batch=1 加速比 | 1.4–2.0× | 1.5–3.0×（强 draft 2.5–3.5×） | 交集 1.4–2.0×，方向一致 |
| 高并发 (32+) | 1.0–1.3× | 0.9–1.25×（可 <1） | 一致：趋近 1 甚至负收益 |
| 机制 | 验证 GEMM 随 batch 增大→compute-bound，draft 收益摊薄 | 同（M=batch×(K+1) GEMM 从 memory-bound 转 compute-bound） | 双源机制相同 |

**结论**: 卡片改为分并发档（batch=1 约 1.4–2.5×；32+ 约 1.0–1.25× 可能负收益），
执行动作要求分档实测。原"1.3–1.8×"单值作废。
**会话**: ego-browser `q3v3-n7-microarch-verify`（p1=ChatGPT, p2=Gemini, 均已登录）。
