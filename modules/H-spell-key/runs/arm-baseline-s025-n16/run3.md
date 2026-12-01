<!-- stage=02.5 arm=baseline run=3 model=qwen3.8-27b-mtp endpoint=127.0.0.1:8787 thinking=False elapsed=2.0s chars=385 -->
```json
{
  "status": "failed",
  "challenge": "TDP数值错误：权威来源[S1]明确指出V100 SXM2的标称TDP为300W，而非陈述中声称的250W（250W是PCIe版本的TDP）。这导致后续算力折算比例计算基础错误（应为180/300=60%，而非72%）。",
  "logic_ok": false,
  "evidence": "来源[S1]直接矛盾：V100 SXM2 TDP为300W，非250W；[S2]虽提及250W但属非权威博客且与官方数据冲突；[S3]无关。",
  "corrected_claim": "在 4×V100 SXM2 集群上，V100 SXM2 的标称 TDP 为 300W；将单卡功耗限额设为 180W 后，GPU 算力上限应按 60%（180/300）折算。"
}
```