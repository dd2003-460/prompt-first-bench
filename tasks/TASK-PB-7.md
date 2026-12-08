# origin: ai · 2026-12-09
# TASK-PB-7: personal-07 笔记本域相图（偏好空间 → 最优候选区域划分）
# D 指令（12-09）："你不会做分支预测或者相图这些吗，分解完全之后按不同偏好给答案呢"
# 本任务卡是唯一指令来源，不读其他规划文件。

## 目标
把 personal-07 gold 树的欠定参数（A# 节点）离散化成参数空间，对每个格点
求 5 候选的目标函数 argmax，输出相图（哪些参数区域哪个候选最优）。

## 输入（只读这三个）
- pfb/bench/personal/gold/personal-07/tree.json（参数轴=A# 节点，候选=5 分支，
  价格/性能=S-a 节点，约束=note 标 source: conditions.json 的节点）
- pfb/bench/personal/conditions.json（laptop 段，strong，C1-C11 约束）
- pfb/bench/questions/personal-07-laptop.txt（目标函数口径=性能/价格，
  性能=本地 27B 推理吞吐）

## 方法
1. 参数轴：从 A# 节点（N-5.x）读出 4 个欠定参数，每个离散化 3-5 档
   （档位取翻转条件里提到的边界值 + 合理中间档）
2. 候选：5 个分支（MBP M 系 / Win+eGPU / 台式+便携屏 / 二手 V100 / 维持现有双机）
3. 每格点每候选求值：性能/价格
   - 价格：S-a 节点区间取中值
   - 性能（27B 吞吐）：用公开规格估算（显存容量/带宽 → tok/s 量级），
     每个估计标来源或"估计"；估不出来的用区间
4. 黑盒节点（B 类）：区间上下界 → 输出乐观/悲观两个包络；
   两包络 argmax 不同的格子 = 不确定带，显式标出
5. 敏感性：吞吐量估计 ±30% 时哪些区域边界翻转？报告翻转敏感区

## 输出
- pfb/bench/personal/phasediagrams/personal-07-phase.md：
  区域表（参数组合 → 最优候选 + 次优 + 领先幅度%）+ 不确定带清单
  + 吞吐量估计来源表 + 敏感性声明
- 顶部标"初版相图，吞吐量估计未实测，待 D 定位后收敛"

## 验收
- [ ] 每格点都有 argmax（含不确定带标注）
- [ ] 5 候选各至少赢 1 格；某候选被完全支配 → 解释为什么
- [ ] 不确定带占比数字
- [ ] 吞吐量估计全部带来源或"估计"标记
- [ ] commit: "personal-battery: PB-7 personal-07 phase diagram (v0, throughput estimates unverified)"
