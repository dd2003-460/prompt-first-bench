# origin: ai · 2026-12-08 · 五段注册（实验/工程线 tasks/closed-loop-agent/ → 单元 G-think-mechanism/closed-loop-agent/）
# idea — closed-loop-agent（闭环研究 agent 系统：两个真缺口的机器可验机制）

## 命题

pfb 闭环研究 agent 系统的两个已确认真缺口可以用**机器可验**的机制补齐，且不依赖模型权重修改：
1. **缺口跨轮持久化**：judge/门禁发现的缺口散落各 run 回执，无全局可查注册表 ⇒ 同一坑会被踩第二次。
2. **记忆写入裁决**：检索层可纯 hook，但写入长期记忆的裁决需要模型参与，该机制未落地。

## 可证伪预言（源自 TASK-PLAN-CLOSEDLOOP 验收标准）

- P1（rework 门禁）：rework-gate.py 负例（造一条未 rework 缺口）⇒ exit 1；正例（已 rework）⇒ exit 0。
- P2（写入裁决）：证据不足的候选记忆必被 reject（27b 裁决 prompt 五原则之「证据不足必 reject」）；3 个 worked example（1 allow/2 reject）跑通且与协议一致。
- P3（lineage 可回放）：对 1 条真实写入回放，输出非空引用链或显式「未被采纳」——CPB 式写入→暴露→采纳链条可验证。
- P4（台账可查）：缺口 schema 过 jsonschema 校验；存量回执回填的历史缺口 grep 可查。

## 架构（D 12-07 确认）

单军师纠偏层（persona-advisor，事件驱动唤醒）+ 单执行线（cc ralph 串行，硬门禁在 lead 跑回执脚本，不焊 worker 内部 hook）+ lead 验收。
