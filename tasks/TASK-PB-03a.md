# origin: ai · TASK-PB-03a gold 树批 1（personal-01..04）
# 载体：sub-27b｜依赖：PB-01+PB-02｜产出：4 域 × {tree.md, tree.json}
# 任务卡是唯一指令来源。

【执行前必读】
1. 读 pfb/bench/personal/conditions.json（条件）
2. 读 pfb/bench/questions/personal-01..04-*.txt（题面，gold 必须覆盖题面要求的拆解维度）
3. 读 /Users/a1-6/Desktop/workspace/projects/decomp/bench/gold-gpu-h100-pcie-sxm/tree.md 和 tree.json（格式先例，两种格式都照抄结构）
4. 增量节奏：每完成 1 域（md+json 两份）commit 一次
5. 树规模控制：每域 12-20 节点（T0 gold 52 节点是强信号域上限；欠定域 12-15 即可，黑盒节点多=如实反映欠定）

## 每域 gold 结构要求

tree.md（树形文本，格式对齐 Q1 gold-gpu-h100-pcie-sxm/tree.md）：
- 根节点 = 题面声明的目标函数（如 personal-03 = 全生命周期持有成本/效用）
- 正交分解：根→2-4 个一级分项（成本侧/效用侧/约束侧），逐层切到叶子
- 叶子停止依据三选一：`leaf S-a`（公开可查：官网/电商价/评测，给价格区间+查询路径）/ `leaf B#`（黑盒：区间+测法，如"通勤效用 [0.5,1.0] 自评量表"）/ `leaf A#`（假设：条件欠定域声明的假设，标"假设 H1: 通勤半径 10km，翻转条件=实际>20km"）
- 图例段 + 黑盒/假设汇总表（同 Q1 gold 尾部格式）
- 顶部注释：origin: ai · 日期 · 节点数/深度/叶子数 · "初版 gold，待 D 修正"

tree.json（机器可读，schema 严格对齐 Q1 gold tree.json）：
```json
{"$comment": "personal-NN gold v0 (待D修正)", "source": "TASK-PB-03a", "node_count": N,
 "nodes": [{"id": "N-0", "label": "...", "parent": null, "split_kind": "split", "formula": "<目标函数或null>", "vars": [...], "children": ["N-1","N-2"], "note": "leaf 类型+停止依据"}, ...]}
```
- id 规则同 Q1：N-0, N-1, N-1.1, N-1.1.1...
- parent 链必须闭合（每个非根节点的 parent 存在于 nodes）
- children 列表 = 该节点的全部子 id
- 叶子节点 children=[] 且 note 含 leaf 类型标记

## 各域根节点与一级分项（口径裁决，照此建根）

- personal-01 longevity: 根=存在延续期望效用/全周期成本；一级={策略空间(冷冻/数字复活/生物延寿/基础设施积累), 每策略的(成本, 存续概率, 存续质量), 约束(法律/伦理/技术成熟度)}
- personal-02 lipstick: 根=单涂使用效用/成本；一级={成本(单价/持久度), 效用(显色/安全/质地), 约束(肤质/场合)}
- personal-03 car: 根=全生命周期持有成本/通勤效用；一级={获取成本, 持有成本(保险/能耗/保养), 残值, 效用(通勤/牌照/家庭), 假设层(通勤半径/牌照政策/油价)}
- personal-04 house: 根=月度居住成本+机会成本/居住效用；一级={买路线(首付/月供/税费), 租路线(租金/押金/涨幅), 机会成本(首付投资收益), 效用(面积/通勤/弹性), 假设层(利率/房价走势/家庭结构)}

## 验收（自验后 commit）

1. 4 域 × 2 文件 = 8 文件齐全，路径 bench/personal/gold/personal-0N/
2. 每份 tree.json：json.load 通过；节点 id 唯一；parent 链闭合；叶子 children=[] 且 note 有 leaf 标记
3. 欠定域（02/03/04）：假设层节点（leaf A#）≥3 个，且 note 含"翻转条件"
4. 无编造 D 偏好：gold 里出现的任何"个人条件"必须能在 conditions.json 找到出处，或标为 leaf A# 假设
5. commit message: "personal-battery: PB-03a gold trees personal-01..04 (v0, pending D review)"
