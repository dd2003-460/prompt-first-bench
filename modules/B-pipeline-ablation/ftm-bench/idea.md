# origin: ai
# 单元: ftm-bench — S5 状态机 F/T/M 三臂（公式注入 vs 文本 vs minimal）

## 命题
把目标函数以公式注入（F）vs 自然语言文本（T）喂给 S5 状态机，拆解质量不同：文本臂的拆解质量优于公式臂（意图完备性假设的 bench 侧检验，与 C-objective-goodhart 的 objfmt-hack 线互补——那边在 B 仓物理执行）。

## 可证伪预言
- P1: T 臂 verified 率 > F 臂（公式臂被 hack/欠分解拖累）（若 F≥T → 公式注入无损甚至更好）。
- P2: M（minimal）臂作为下界显著低于 F/T（否则 F/T 的优势无从谈起）。
