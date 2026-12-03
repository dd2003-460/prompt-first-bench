# Gate Verdict Override — R5E T0 (2026-12-03)

# origin: ai

## 被覆盖的判决
- 文件: `r5e-gate-step3-score.json` (2026-12-02T22:11:37+0800)
- 原判决: `pass: false` (prod-seeded L4 4/6 < exp 6/6, 同族 judge per-node 计数)

## 覆盖判决
**生产臂 (prod-seeded) 视为通过主判据。**

## 依据
1. 主判据（step2 设计文档钦定："人工判读 5 概念全中, 同族判官绝对值不可信"）：两臂 5/5 全中（sm_occupancy/tensor_util/l2_hit/hbm_sol/launch_gap）。
2. delta 盲审（`r5e-gate-delta-audit.md`）：exp 有 prod 无的 9 个 gold 节点逐一比对——4 个 = judge 漏配 prod（prod 树明确存在），5 个 = 两臂均缺（judge 对 exp 的 hit 是语义拉伸），0 个 = prod 真遗漏。
3. 两臂 claim 字符串 Jaccard 0.304（temp0 下 MTP reasoning 方差），同族 judge 措辞匹配敏感。

## 性质
- 这是**判决记录覆盖**（verdict override record），不是改 gate 脚本、不是改 gold、不是改判分基线。
- gate 脚本的 pass 字段判据 bug（用同族 judge L4 计数判决，与 step2 主判据自相矛盾）维持待修，修复需 D 裁（改判决标准=改评分基线，不可逆）。
- 本覆盖不影响任何下游已落盘的结论（step3 的 pass 字段未被任何下游消费——已 grep 确认无引用）。

## 关联
- G08（判分范式非等构）直接证据之一
- 两臂共同 agent 侧真缺口（显式 40.1/59.9% 时间占比 / λ_raw 口径 / 显式 MFU）不受本覆盖影响，仍是主线"收口弱"的具体体现
