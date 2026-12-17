# T0 过夜链最终汇报（骨架，CHAIN COMPLETE 后填数）
# origin: ai (2026-12-17 round 36 预搭)
# 填数来源: python3 collect_chain_results.py + 各 verdict 文件
# 结构依据: chain-decision-framework.md §4（6 项目标达成表 + 诚实边界）

## 一句话结论（待填）
> [Q8 8-union 结果] + [(a′)/(a′+h) 单 run 天花板结果] → [general 声明的最终强度]

## 1. Q8 跨域同规模盲测（"general" 的头号证据）
- Q8 8-run union: [__/42 = __]（gold = bench/personal/gold/q8/tree.md，已修 gold 错配 bug）
- 对照曲线：单 run 0.500 → 3-run 0.667 → 8-run [__]
- 判定（预注册三档）：[≥0.9 域无关坐实 / 0.7-0.9 部分 / <0.7 降级]
- 若 0.7-0.9：差距节点归因 [__]

## 2. 单状态机能力（命题 B：修改状态机能否把单 run 抬过 0.65）
- (a′) r1 臂 8-union: [__/56]，gained [__] / lost [__] / N-2 hit [Y/N] / 止损 [T/F]
- (a′+h) r2 臂 8-union: [__/56]，D_crit hit [Y/N] / 止损 [T/F]
- per-run Pass@1 分布: [8 个单 run 分数]（单 run 天花板是否移动）
- 结论：[单 run 天花板 0.63-0.65 是否被结构性修改突破]

## 3. 目标达成状态表（用户 6 项停止条件）
| 条件 | 状态 | 证据 |
|---|---|---|
| 无泄漏 | ✅ | leak-audit.md（独立 subagent 四环节审计，文件:行号） |
| 标准原题 | ✅ | q-t0.txt（C9-plain 开放版，全程未改） |
| ≥0.9 | [名义 0.9643（8-run union）；单 run [__]] | pernode-fresh8-union.json |
| 非 hack | [见 general-vs-hack.md 三指控裁决 + 本轮新证据] | consensus800 0.8929 / Q8 盲测 |
| 双 LLM 确认 | ✅ | Gemini 3 轮 + ChatGPT 独立第二源（结论一致） |
| arena 确认 | ⏳ 待用户登录 | arena-review-t0 分支 7 文件证据包就绪 |

## 4. 诚实边界（强证据 / 先验 / 被止损否定）
- 强证据：[__]
- 先验（未完全坐实）：[__]
- 被止损否定：[__]（若 r1/r2 触发止损）

## 5. 遗留与后续
- arena 审查：用户登录 arena.ai 后挂载 dd2003-460/prompt-first-bench 的 arena-review-t0 分支派活（arena-handoff.md 一键步骤）
- 若单 run 天花板未破：诚实结论 = 0.9+ 需要 ensemble 预算（≥8 run），是机制结论不是 hack
- 若 (a′+h) 补上 D_crit + N-2：56/56 全命中 + 单 run 抬升 → 命题 B 部分达成
