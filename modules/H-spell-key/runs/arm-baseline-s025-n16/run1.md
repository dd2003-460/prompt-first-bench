<!-- stage=02.5 arm=baseline run=1 model=qwen3.8-27b-mtp endpoint=127.0.0.1:8787 thinking=False elapsed=4.6s chars=523 -->
```json
{
  "status": "failed",
  "challenge": "数值错误：V100 SXM2 的标称 TDP 并非 250W，而是 300W。250W 是 V100 PCIe 版本的 TDP。来源 [S1] 明确指出了这一区别，而陈述中将 PCIe 的参数误用到了 SXM2 上，导致基础数据错误。",
  "logic_ok": false,
  "evidence": "来源 [S1] 直接指出 V100 SXM2 TDP=300W，V100 PCIe TDP=250W，与陈述中 'SXM2 ... 250W' 矛盾；来源 [S2] 虽提到 250W 和 72%，但其描述与权威 datasheet [S1] 冲突，且通常 SXM2 功耗更高，故认定 [S1] 为准，陈述事实错误。",
  "corrected_claim": "在 4×V100 SXM2 集群上，V100 SXM2 的标称 TDP 为 300W；若将单卡功耗限额设为 180W，GPU 算力上限应按 60%（180/300）折算。（注：若原意是指 PCIe 版 V100，则 TDP 为 250W，折算比例为 72%。）"
}
```