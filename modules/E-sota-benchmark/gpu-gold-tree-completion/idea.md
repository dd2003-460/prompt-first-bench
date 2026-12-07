# origin: ai
# gpu-gold-tree-completion — 命题与预言（补段，据 design.md 反推，置信度中高）

## 命题
gpu gold 树（bench/rubric-v3/ablation/gold-tree.md，31 节点）可以被完善到：微架构显式分解（SM/TensorCore/L2/INT8 kernel 不藏 MFU/η_bw 黑盒）、TCO 分解正交且份额和=100%、覆盖多种显卡（V100/TPU/片上内存）、只留旗舰变体。

## 可证伪预言
- P1: MFU/η_bw 黑盒可展开为可测量的子项（每项有 NCU 测法）。若展开出的子项彼此量纲不齐、不能独立测量 → 显式分解不成立，退回黑盒+条件化参考值。
- P2: TCO 现有分解（42.8%+49.3%+8.0%）经补项后可保持正交且和=100%。
- P3: 现有 gold 树公式对新硬件（TPU/片上内存）可迁移。TPU 无 SM/TensorCore → 若不迁移则该预言被证伪，需分硬件族公式。
- P4（后续被证实，见 report）：D 提议的 MFU 4 因子乘法分解（SM 占用率×TensorCore 利用率×L2 命中率×kernel 效率）不成立。

## 验收
每个子项：NCU 测法 + 条件化参考值（带模型/batch/精度出处）；统一区间不存在时不强凑（2026-11-19 规划修正）。
