# idea · rsi-pilot（质疑状态机端到端验证）
# origin: ai · 2026-12-08 补写（自 design.md + INDEX.md 抽取）

## 命题
质疑状态机（d-general-judgment/data/questioning-state-machine.md）不只是纸上机制，
而是**端到端可用**的：用它分解主线 → 缺口注册表第一实例 → 选最便宜缺口 →
产出可测量改进（A/B 判决）→ 写回系统。本 run 本身就是状态机的端到端验证（对应 G4：
verdict 是否真的改变系统行为）。

## 可证伪预言（源自 design.md R1 + sm-run 预注册）
- R1 四刀质疑：对主线前提做方向/前人/更快/性价比四刀，至少 2 刀反驳不了 → 进缺口注册表。
  （实际：方向→G1、前人→G2 成立；更快/性价比可反驳→丢弃。conf 0.8，design.md R1 节）
- sm-run4 流程级 A/B v1（事实层植入）：预注册判据见 data/sm-run4-ab-preregistration.md；
  结果 Δ=0 判据混淆 → 判决 G4 重开（INDEX.md 台账）。
- sm-run5 流程级 A/B v2（假设层植入）：binary 检出 H1/H2 两假设，
  预注册先于数据 commit（data/sm-run5-ab-preregistration.md）。

## 与主线关系
关联 goal：research-agi-budget（主线）。D 2026-11-28 原话："最便宜的是你直接开始分解规划
我要的东西，然后拿这套做出来有实际提升的，那不就是 rsi 了"（design.md 来源行）。
