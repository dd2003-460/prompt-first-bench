# idea · d-general-judgment（D 式 General 判断）
# origin: ai · 2026-12-08 补写（自 design.md + data/s5-intervention-design.md 抽取，非凭空）

## 命题
27b 做 research 判断时卡在"框架内优化"（1 分），缺的是**先验怀疑姿态**——
D 是"看到一个东西就下意识质疑好不好走"（先验），27b 是"看到具体问题才质疑"（被动缺口检测）。
干预目标：把 27b 从 1 分（框架内优化）推到 2 分（跳出框架重定义问题）。

## 可证伪预言（源自 s5-intervention-design.md，27b 基线 n=3 稳定后设定）
- P1：A1 臂（prompt 暗示 4 维：质疑方向/查前人/找更快/性价比）总分 > 中性基线 4/8。
- P2：A2 臂（仅注入怀疑姿态、不给维度提示）总分 ≤ 基线——若成立，说明"姿态"本身不够，
  需要维度级脚手架。
- 判据：s1-rubric.md 4 维各 0/1/2，总分 0-8；只看输出文本可观察内容。

## 与相邻单元的关系
- 机制定义在本单元（data/d-style-questioning-mechanism.md + questioning-state-machine.md）。
- 实验系列在 rsi-pilot/（状态机端到端验证），战略层判断在本单元。
