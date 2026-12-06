# verify.md · pfb-gold-completion 前后对照验证

> origin: ai · 2026-12-06 · Lead 独立核验（改前值从 git 历史 40457a220 取，非凭记忆）

## 验证矩阵（改前基线 @40457a220 vs 改后实测 @36d30039e）

| 项 | 改前 | 改后 | 判定 |
|---|---|---|---|
| winner | 3090×4 nvfp4 | 3090×4 nvfp4 | ✅ 一致 |
| c_pass (winner) | 0.2563 ¢ | 0.3322 ¢ | ✅ 修复生效：×1.296 = (13.5+4)/13.5，KV 进 decode 分母的精确算术后果 |
| 3090×4 bf16 c_pass | 1.0251 ¢ | 1.1010 ¢ | ✅ 同向 ×1.074（bf16 权重 54GB，KV 占比小，增幅小于 nvfp4） |
| 精度比 bf16/nvfp4 | 4.00× | 3.31× | ✅ 修复后更真实（KV 项压缩了量化优势的虚高部分） |
| kv_bytes_tok (变量表) | 0.5 MB/tok [待核验]（→ 64K 下 32 GB/流） | 0.0625 MB/tok = 65536 B/tok（HF Qwen3.8-27B config 一手：hybrid 16/64 full-attn, 4 KV 头, head_dim 256, bf16；→ 64K 下 4.0 GiB/流） | ✅ 修正 8× 高估，来源从"树估算"升级为"一手 config" |
| gold kv_cache_bytes_tok | ~262144 B/tok 树估算 [待核验] | 65536 B/tok + 一手出处 | ✅ |
| thr_decode 公式 | n·bw·eff/W（无 KV） | n·bw·eff/(W+KV)（T0 形式） | ✅ |
| 可行域 n_feasible | 142/160 | 152/160 | ✅ KV 32GB→4GB 放宽显存约束，10 个组合变可行（方向正确） |
| margin (winner vs runner-up) | 2.4% | 2.4% | ✅ 不变 |
| GPU 目录 | 5 款（3090/a100/l40s/m2u/v100） | 16 卡（NVIDIA 10 + AMD 2 + Apple 4），check-completeness OVERALL PASS | ✅ 验收②达成 |
| 完整性检查 | 无（checker 未建） | 非空 94.6% (174/184 可填分母) / 真缺口 5.7% (10/176) / 说明性缺失 24 格排除分母；selftest 负例 FAIL + 正例放行双通过 | ✅ 尺子本身已验证（坏尺子修复：三态分离） |
| winner 敏感性 | 无（修复前无 KV，扰动结论会失真） | 38 变量 ±10/20/50%：winner 仅 5 类物理合理扰动翻转（质量门→bf16；3090 带宽−50%→v100×4；主机扩展因子−50%→3090×8；fp8/int8 权重−50%→对应精度），无不可解释翻转 | ✅ 验收③达成 |
| judge 漂移防护 | 无版本标记 | meta.judge_version=fix-kv-20261206 + kv_source + kv_bytes_tok | ✅ 跨版本比较有锚 |

## 结论

三个验收项全部达标：①公式符合 gold（arena 环外核验发现 KV 漏项 → 修复 → 复算锚点 0.3322 精确吻合，偏差 0%）②GPU 目录 16 卡 OVERALL PASS ③winner 带敏感性且翻转全部可物理解释。

## 残留问题（不阻塞收口，标 [残留]）

1. **[残留] 题面模型名 "Qwen3-27B" vs 实际 Qwen3.8-27B（hybrid）**：KV 主值按实际部署模型 Qwen3.8-27B 取（65536 B/tok）。若题面严格指非 hybrid 的 Qwen3-27B（64 层全 full-attn），KV = 262144 B/tok（16 GiB/流），c_pass 会进一步上升。已标在 gold §2 变量表，不影响 winner 方向（3090×4 nvfp4 在两种 KV 口径下均为 winner，KV 增大只压低 decode 吞吐、对所有硬件同向作用）。
2. **[残留] PUE/主机功耗是否进成本**：当前只算 IT 功耗（题面三项成本口径）。arena 判"应进 PUE"会翻 ×4→×5/×6，未决，不影响本 goal 收口（口径已在 gold 声明）。
3. **[残留] u/duty 合并**：审查报告建议 duty_cycle 与 utilization 合并为单一 u（T0 口径 U=0.35），本轮按最小修未动（锚点 0.3322 不含此改），留待下一轮口径统一。
