# idea · learn-to-think（让 27b 学会 D 式思考）
# origin: ai · 2026-12-08 补写（自 data/decomposition.md + design.md 抽取）

## 命题
D 2026-11-25 00:21 微信指令："让 qqbot 加个这样的目标，如果能思考得很好，离 AGI 就几乎更近了"。
目标：本地 27b + prompt/hook（不改权重）学会 D 式思考——第一性原理 → 机制层 → 可检验预言，
压缩-解压往返无损，带预言质量约束。D 的 taste 判据：general（=简洁压缩）+ 符合实际 + 有预言力。

## 可证伪预言（design.md 改动项 1/3，预注册 exp03-armc-prereg-20261125.md）
- 臂 C（新跑 3 次，temp 0.7/max 1024，与 T2 同参保可比）四维判据：爬层/预言力/边界/flip。
  H1 可证伪假设 + 失败降级已预注册（commit 5e6294aba 首预注册 + b02786033 补降级节，
  数据未跑红线未破）。
- 04-eval 三维判据：(压缩比, ε_rep[=align], ε_pred)；ε_pred = held-out 预言命中率
  （N=3 起步，命中 1 即过）。form 降为 ε_rep 廉价代理，不新增平铺维度。

## 与 think-trigger 的关系
本单元测"能不能学会"（学习/内化侧），think-trigger 测"什么时候触发"（触发层）。
判据 1-3 显式引用 think-trigger/preregistration.md，0 处重抄（design.md 改动项 4 同源纪律）。
