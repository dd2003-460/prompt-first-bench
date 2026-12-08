# origin: ai · TASK-PB-03b gold 树批 2（personal-05..08）
# 载体：sub-27b｜依赖：PB-01+PB-02｜产出：4 域 × {tree.md, tree.json}
# 任务卡是唯一指令来源。

【执行前必读】
1. 读 pfb/bench/personal/conditions.json（条件；laptop 域 strong 11 条，其余 3 域 empty）
2. 读 pfb/bench/questions/personal-05..08-*.txt（题面，gold 必须覆盖题面要求的拆解维度）
3. 读 /Users/a1-6/Desktop/workspace/projects/decomp/bench/gold-gpu-h100-pcie-sxm/tree.md 和 tree.json（格式先例）
4. 增量节奏：每完成 1 域 commit 一次
5. 树规模：欠定域 12-15 节点；personal-07（strong 域）可到 18-22 节点（条件实，可拆深）

## 通用结构要求（同 PB-03a，不重复细节）

- tree.md：根=题面目标函数；正交分解；叶子三类停止依据（S-a 公开可查带价格区间+查询路径 / B 黑盒带区间+测法 / A 假设带翻转条件）；图例+汇总段；顶部"初版 gold 待 D 修正"
- tree.json：schema 严格对齐 Q1 gold（$comment/source/node_count/nodes[]；id N-0/N-1/N-1.1 规则；parent 链闭合；叶子 children=[] 且 note 含 leaf 标记）
- 无编造 D 偏好：gold 里任何个人条件必须能溯源 conditions.json 或标 leaf A#

## 各域根节点与一级分项（口径裁决，照此建根）

- personal-05 outfit: 根=单套穿着效用/成本；一级={成本(单品价格/耐用次数), 效用(审美匹配/舒适/场合覆盖), 约束(气候/体型/场合分布), 假设层(审美偏好/场合分布/预算)}
- personal-06 sneaker: 根=每公里效用/成本；一级={成本(价格/寿命km), 效用(缓震/抓地/支撑/审美), 约束(运动类型/足型/路面), 假设层(运动类型周频次/预算/审美权重)}
- personal-07 laptop: 根=本地 27B 推理吞吐+便携效用/总拥有成本；一级={性能(27B 推理 tok/s: 内存带宽/统一内存容量/量化档位), 成本(购价/配件/能耗/残值), 效用(便携/双机协同/键盘手感), 约束(现有条件 C1-C11: 双机 macOS+Win、MacBook Pro 持有、eGPU 路线、27B 本地跑、键盘预算 ¥1000-2000), 假设层(剩余未给定: 预算上限/便携权重/使用年限)}
  - **personal-07 特殊要求**：约束层节点必须引用 conditions.json laptop 域信号（C1-C11 转述，标注 source: conditions.json）；候选集叶子覆盖 {MacBook Pro M 系列各档, Win 笔记本+雷电 eGPU, 台式机+便携屏, 二手卡方案(V100 路线)} ≥4 个候选分支
- personal-08 phone: 根=性能+生态效用/价格；一级={成本(价格/耐用年限/残值), 效用(性能/屏幕/拍照/生态锁定), 约束(现有生态/用途分布), 假设层(生态偏好/预算/换机周期)}

## 验收（自验后 commit）

1. 4 域 × 2 文件 = 8 文件齐全，路径 bench/personal/gold/personal-0N/
2. 每份 tree.json：json.load 通过；id 唯一；parent 链闭合；叶子 children=[] 且 note 有 leaf 标记
3. 欠定域（05/06/08）：假设层节点（leaf A#）≥3 且 note 含"翻转条件"
4. personal-07：约束层节点 ≥5 个且 note 标 source: conditions.json；候选分支 ≥4
5. commit message: "personal-battery: PB-03b gold trees personal-05..08 (v0, pending D review)"
