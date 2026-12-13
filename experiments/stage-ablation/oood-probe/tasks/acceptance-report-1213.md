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

## 验收判据 (D 明天核)
1. [ ] r18 终态 pending 显著低于 r17 (drain 生效)
2. [ ] r18 final_state 不再是 incomplete, 或 pending 有明确去向
3. [ ] drain 有界 (≤3 批, 零进展即停) — r18 日志可见
4. [ ] 值传播扫描在 r18 上可复现 (修订对 + stale 命中)
5. [ ] 口径: r17/r18 差异含采样噪声, drain 净效果以 r18 日志 drain 段为准

## 诚实声明
- r17/r18 是两次独立 LLM 跑, 非确定性; 若 r18 未跑完 (进程被杀/vLLM 挂), 本报告标 [残留], 不假装完成。
- 本 goal 只"看见"不"治好": drain 回收 pending 拿终态判定, 值传播 stale 只报告不触发 rework。
