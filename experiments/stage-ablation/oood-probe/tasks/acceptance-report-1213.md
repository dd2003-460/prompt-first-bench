# r17/r18 接力验收报告

# origin: ai · 2026-12-13 · D 睡前指令: 这些写入 goal, 明天验收

## 背景
- D 信号: "目前貌似连跑分解好的规划也没做到"
- 根因: r13/r15/r16 全部 max_nodes 顶停, 终态 74-86 pending 从未被验证 (验证队列饥饿)
- 修复 W0: 终态验证 drain (commit 567273ca3) — 主循环 STOP 后有界回收 pending (单批40/最多3批/零进展即停)
- r17 = 旧代码基线 (无 drain); r18 = 新代码 (带 drain + 值传播扫描)

## 终态对比
| 指标 | r17 (基线) | r18 (带 drain) |
|---|---|---|
| 节点数 | 320 | 320 |
| final_state | incomplete | incomplete |
| 耗时 | 138min | 210min |
| rework | 249 | 273 |
| **终态 pending** | **76** | **0** |
| verified | 195 | 201 |
| degraded | 49 | 119 |

## drain 效果 (r18 日志内部 before→after, 净效果以此为准)
- `[SM] final-verify-drain 批1: 40 个 pending → 40 个获终态判定 (累计 40)`
- `[SM] final-verify-drain 批2: 28 个 pending → 28 个获终态判定 (累计 68)`
- `[SM] final-verify-drain 完成: 剩 0 个 pending`

## 值传播一致性扫描
| | r17 | r18 |
|---|---|---|
| 修订对 | 0 | 0 |
| stale 命中 | 0 | 0 |
| 命中节点 | [] | [] |

## 验收判据 (Lead 已逐项核验, D 复核)
1. [x] r18 终态 pending 显著低于 r17 (drain 生效) — **r17=76 → r18=0** (Lead 独立复算两树 JSON, 非引 relay 汇报)
2. [x] r18 pending 有明确去向 — 68 个积压全部获终态判定: 201 verified + 119 degraded + 0 pending。**注意: degraded 49→119 大涨, 说明清掉的积压里相当部分是"验证不过/无法验证"而非全变 verified — drain 把"未知"变成"已知不可验证", 是设计语义 (拿终态判定, 不强判过), 但树的质量问题 (为何 119 个 degraded) 是下一个该挖的坑, 不属于本 goal**
3. [x] drain 有界 — 实际 2 批 (40+28) 即清零, ≤3 批上限未触顶; 零进展即停逻辑在 mock 测试验证
4. [~] 值传播扫描可复现 — r17/r18 均零修订对零命中, 负对照 2/2 pass; **正例召回仍未验证** (r16 是唯一正例样本, r17/r18 采样都没产生求和修订事件)。口径: 检测器"不误伤"已两独立树验证, "能抓到"仍单样本
5. [x] 口径声明 — r17/r18 独立 LLM 跑, 差异含采样噪声; drain 净效果以 r18 日志 drain 段为准

## 诚实声明
- r17/r18 是两次独立 LLM 跑, 非确定性; 若 r18 未跑完 (进程被杀/vLLM 挂), 本报告标 [残留], 不假装完成。
- 本 goal 只"看见"不"治好": drain 回收 pending 拿终态判定, 值传播 stale 只报告不触发 rework。
