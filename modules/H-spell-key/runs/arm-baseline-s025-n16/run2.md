<!-- stage=02.5 arm=baseline run=2 model=qwen3.8-27b-mtp endpoint=127.0.0.1:8787 thinking=False elapsed=2.8s chars=448 -->
```json
{
  "status": "failed",
  "challenge": "核心参数错误：V100 SXM2 的官方标称 TDP 为 300W，而非陈述中的 250W（250W 是 PCIe 版的 TDP）。这导致后续基于 250W 计算的 72% 折算比例在物理事实上是错误的（实际应为 180/300 = 60%）。",
  "logic_ok": false,
  "evidence": "来源 [S1] 明确指出 V100 SXM2 TDP 为 300W，与陈述中的 250W 矛盾；虽然 [S2] 支持了 72% 的说法，但其前提（250W）已被 [S1] 证伪，且 [S2] 为非权威博客，权威性低于官方 Datasheet。",
  "corrected_claim": "在 4×V100 SXM2 集群上，V100 SXM2 的标称 TDP 为 300W；将单卡功耗限额设为 180W 后，GPU 算力上限应按 60%（180/300）折算。"
}
```