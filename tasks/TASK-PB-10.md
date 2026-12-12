# origin: ai · 2026-12-09
# TASK-PB-10: personal gold 树值层字段补全（对标 Q1 GPU gold schema）
# D 指令（12-09）："你确定只有这些吗，对标gpu gold怎么对标的"
# 本任务卡是唯一指令来源。

## 背景（Lead 机械 diff 结论，不用重查）
Q1 gold（/Users/a1-6/Desktop/workspace/projects/decomp/bench/gold-gpu-h100-pcie-sxm/tree.json）
的节点字段比 personal 8 棵 gold 多三组：
- constant_of：S-a 叶子的真实值+来源，格式 "989 TFLOPS (规格页, 数值属值层 C4)"
- contradiction_status（全节点）+ contradiction_observed_at（ISO 8601）
- pending_verify：待核验标记（Q1 有 1 个）
personal 8 棵树的值目前埋在 note 文本里，值层 judge 读不到。

## 任务
对 pfb/bench/personal/gold/personal-01..08/tree.json 各补三组字段：

1. **constant_of**：每个 leaf:S-a 节点，从 note 抽出数值/区间，写成
   constant_of: "<值或区间> (<来源: 规格页/定价页/量级估计>, 数值属值层 C4)"
   - 值必须与 note 原文一致，不改数
   - 无具体值的 S-a（只有查询路径的）constant_of 写 "区间未定, 查询路径见 note"
2. **pending_verify: true**：所有值标"量级估计"的节点加此字段（judge 值层会跳过/降权）
3. **contradiction_status: "unsplit"**：全部节点（对齐 Q1 初始态）
   + contradiction_observed_at: "2026-12-09T<当前时刻>+08:00"

tree.md 同步：不要求重写，但每棵 tree.md 头部加一行
"# 2026-12-09: 值层字段补全 (constant_of/contradiction_status/pending_verify, 对标 Q1 schema)"

## 验收
- [ ] 8 棵 tree.json 全部节点有 contradiction_status
- [ ] 每个 leaf:S-a 有 constant_of（值与 note 一致，grep 抽 3 域×2 节点核）
- [ ] 量级估计节点全部有 pending_verify
- [ ] json.load 全过 + id 唯一 + parent 链闭合（重跑一遍 PB-03b 的机械检查）
- [ ] 重跑 judge-structure selftest 8 域，gold_self 仍 =1.0（字段补全不能破坏结构判分）
- [ ] commit: "personal-battery: PB-10 value-layer fields (constant_of/contradiction_status/pending_verify) aligned to Q1 schema"

## 注意
- 只加字段，不改既有字段值、不动节点结构
- 增量 commit：每 2 域一次防截断
- 并发 sub 在跑（PB-7 相图，只写 phasediagrams/），git add 用显式路径
