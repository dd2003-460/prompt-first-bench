# Q3 SLO 有效性核验（2026-12-01）

## 问题
gold/Q3.md 里的 SLO 数字（TTFT p99<2s, TPOT p99<60ms, 并发≥8, 3090×4/96GB）是 AI 写 gold 时加的，原题没有。这些数字是编造的还是工程上合理的？

## 核验方式
ego-browser → ChatGPT（已登录），问"这三项 SLO 在 4×3090 跑 27B FP16 上是 reasonable/aggressive/unrealistic？"

## ChatGPT 回答（2026-12-01）

| 指标 | 判断 | 理由 |
|------|------|------|
| TTFT p99 < 2s | **aggressive** | 1500-token prefill 在 4×3090 TP=4 上受 PCIe 通信和 prefill 吞吐限制，尾延迟尤其难控制 |
| TPOT p99 < 60ms | **aggressive** | 相当于每用户持续约 16.7 tokens/s；并发 8 有希望，但 p99 比平均值严格得多 |
| 并发 ≥ 8 | **reasonable** | 27B FP16 分片部署后，并发 8 在显存和计算上都可行 |

**KV 预算**：96GB - 54GB 权重 ≈ 42GB 给 KV cache。
- 并发 8：3.9 GiB（非常充裕）
- 并发 16：7.8 GiB（现实）
- 并发 32：15.6 GiB（显存层面现实，但吞吐与尾延迟可能成为瓶颈）

**实测参考**（社区，非独立实验室）：
- Qwen3.8-27B BF16, TP=4, PCIe 互联, 4×3090
- 并发 8：单用户 33 tok/s，总 239 tok/s
- 并发 32：单用户 16 tok/s，总 433 tok/s，TTFT 均值 ~9.5s
- 测试用 1024 input / 1024 output，与目标 1500/500 不完全相同

**最终判断**：
- 没有一项属于物理上 unrealistic
- 42GB KV 预算足以支持 8-32 并发
- 真正的风险不是显存，而是 4×3090 的计算吞吐、PCIe Tensor Parallel 通信和 prefill 排队
- 建议分两级：基础 SLO（并发 8, TPOT p99 < 60ms）/ 严格 SLO（并发 8, TTFT p99 < 2s + TPOT p99 < 60ms）

## 对 gold 修法的决策

SLO 数字是 **aggressive 但 feasible**（不是编造的）。修法②（题面补 SLO 约束）：
- 题面从"固定服务器"改为"固定服务器 + 具体硬件 + 具体 SLO"
- gold 保持不变（SLO 节点本来就是合理的工程约束）
- 消除"题面←gold 泄漏"（题面现在是自洽的，不是从 gold 抄的）
- 模型可以命中 SLO 节点（因为题面给了这些数字）

**来源标注**：SLO 数字最初是 AI 写 gold 时加的（原题没有），ChatGPT 验证为 aggressive 但 feasible。不是"从生产实践来的"，但工程上合理。
