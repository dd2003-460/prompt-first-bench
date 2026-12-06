# origin: ai

# verify.md — T18 整合前后对照（04-verify gate）

**日期**：2026-12-03
**改动范围**：T18 per-node 重判发现整合进论文（4 处正文编辑 + claim 升格 + 摘要对齐 + Makefile 冷编译修复）
**改前基线**：commit 394f82e1d 之前（redteam-external-20261203.md 对应的论文版本）

## 对照表

| 维度 | 改前 | 改后 | 变化 |
|------|------|------|------|
| coverage 趋势论证 | "可能被长度污染"（hedged，§6 只说 upper bound） | "32K 免疫仪器下趋势不复现"（§6 第三观察 + claim iii） | 论证强度 ↑：从"可能有问题"到"换了仪器趋势消失" |
| 定义层 vs 执行层 | 隐含（OOD 附带信号未消化，G08 缺口清单 [待核验]） | 显式 claim（§6 新段：19 hit 全落 8 个指标/公式定义级叶，13 个测量执行级叶 0 hit）+ 第四设计推论（§9） | 从隐含信号升格为显式可引用 claim |
| 摘要 vs 正文一致性 | 摘要"coverage trends upward with budget"（正面）vs 正文"趋势不可靠"（矛盾） | 摘要与正文对齐（"same-family judge's coverage score trends upward... but under a 32K-immune per-node re-measurement the trend does not reproduce"） | 消除内部自相矛盾（红队双源判 desk-reject 风险的根源） |
| 冷编译 | `make clean && make` → bibtex 在空 aux 上 abort（exit 12） | `make clean && make` → exit 0，13 页 PDF | 投稿打包可复现 |
| 衰减口径 | "five to eight"（0.286/0.064=4.5x，夸大） | "about five"（准确） | 审稿人复算不会抓 |

## 验证方法

- 改前数字：redteam-external-20261203.md（Gemini + ChatGPT 双源，T18 之前）
- 改后数字：q9-pernode-rescan-summary-20261203.json（252/252 判分，一手脚本输出）
- 编译验证：`make clean && make` exit 0，13 pages，219647 bytes
- 内部一致性：grep 6 个锚点全部命中（Three further / clean 50-node anchor / claim iii / third independent check / fares no better / fails under 32K-immune）

## 残留问题

0. **摘要/intro 结论句 "and coverage"（已修）**：T18 整合后摘要前半已写"coverage trend does not reproduce"，但摘要结论句、intro 结论句、Contribution 1 仍写"buys/controls volume **and coverage**"——自相矛盾。coverage 半 claim 被 T18 削弱，只剩 volume（字符数 6.6k→49.7k，7.5x，铁实）站得住。修法：三处删掉 "and coverage"，保留标题句式（标题待 D 裁，不动）。
1. **标题**："Compute Budget Is a Cost Knob, Not a Quality Knob" — 红队双源判二元措辞 desk-reject 风险。T18 整合后正文诚实度提升，但标题未改（待 D 裁）。候选方向：从二元否定改为"budget 买 coverage 的凹形前沿 + 质量轴 inconclusive（受判官仪器上限限制）"。
2. **n=3 功效**：σ≈2.7-4.3 下 CI 宽于档间 delta，300 不是统计可靠最优点。正文已降级为"成本效率工程启发式"，但未给 bootstrap CI。
3. **单模型单 harness**：claim 限于 27B + 本 harness，benchmark 已冻结供外部复测，但本文未做跨模型验证。

## 结论

T18 整合使论文从"coverage 可能被长度污染（hedged）"升级为"coverage 趋势在 32K 免疫仪器下不复现（stronger）"，同时消除了摘要-正文矛盾和红队指出的最大 desk-reject 风险。Makefile 冷编译修复使投稿打包可复现。残留 3 项中，标题修订需 D 签字，其余 2 项已在正文中诚实降级。
