# origin: ai
# 单元: t23-hetero-judge — T23 金差距诊断 + 异族 judge 通道

## 命题
pfb 执行工件达不到 gold 的根因在检索层（断网环境下 S2/S3 调研阶段名存实亡），不是 gold 太难；异族 judge 一旦通道打通，能对同族 judge 结论做方向级复核。

## 可证伪预言
- P1: 恢复检索通道后 S2/S3 臂的 gold 覆盖率显著上升（若不升 → 瓶颈在生成侧）。
- P2: semi-hetero judge（Qwen2.5-7B）与同族 27b 的臂排序一致率可量化，且差异模式可归因（若完全随机 → 该 judge 不可用作复核）。
