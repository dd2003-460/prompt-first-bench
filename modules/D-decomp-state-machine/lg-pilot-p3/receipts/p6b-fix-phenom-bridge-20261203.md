# P6b-fix L1 回执 — pipeline bridge phenom 计数修复 + PIPE-P 场景 · 2026-12-03

## 范围
pipeline.py（bridge_02_to_025 计数 + PIPE-P 场景）+ run.py（PIPE_SCEN 加 PIPE-P）
+ p2 fixtures（gpu-bench-notes.md 新增，PIPE-A 多源化）。L2 已收口于 b65072fc3，未碰 graph025.py。

## 改动清单
### pipeline.py（净增 ~10 行）
1. `bridge_02_to_025`：status 判定改用真实源计数 `real = len(list(g.get("sources", [])))`
   （旧版 `srcs=["query:..."]+srcs` 把 query 计入源，致 phenom 分支永不可达）：
   real>=2→ok / real==1→single-source / real==0 且 status==phenomenological→phenomenological /
   real==0 且非 phenom→dropped（现状保留）。evidence 展示行保留 query 行（展示≠计数）。
2. `run()`：PIPE-P 场景 env 叠加 `INJECT_PERSISTENT_PENDING=1`（02 g2 走 BOGUS_QUERY 零命中）。
3. gate 判定：`gate:PASS` → `gate:PASS` 或 `gate:PHENOM-PASS`（02 搜索穷尽合法终态）。
4. `main()` 场景表加 PIPE-P；docstring 更新。

### run.py（净增 2 行）
`PIPE_SCEN` 加 `"PIPE-P": {"INJECT_PERSISTENT_PENDING": "1"}`。

### p2 fixtures（新增 1 文件）
`gpu-bench-notes.md`：跨域证据文件，正文提及三 gap 检索词（roofline knee /
dram__throughput / energy_per_token）。作用：PIPE-A 每 gap 从 1 真实源→2 真实源，
修复后 PIPE-A 恢复全链 happy path（见下"PIPE-A 回归预期修正"）。

## PIPE-A 回归预期修正（Lead 规划错误的更正记录）
任务书原写"PIPE-A 行为预期不变（其 fixture 命中数决定 status）"——**此预期写错**。
PIPE-A fixture 每 gap 实际只有 1 个真实源（roofline-notes.md 等各命中 1 gap），
旧代码 query 计入=2→ok，修复后 real=1→single-source→02.5 arena interrupt，
PIPE-A 从全链 happy path 变为停在 02.5 外查。
**修法（Lead 决策，非放宽判定）**：富化 fixture（gpu-bench-notes.md 使每 gap real=2→ok），
不改阈值（real==1→single-source 语义正确，放宽=废掉修复，1 源弱证据将逃过外查）。
sub 独立发现同一问题（20:49 transcript），Lead steer 钉死修法方向。

## 验收（Lead 独立复跑，2026-12-03 20:56，clean 状态文件后）
| 场景 | exit | 关键断言 | 结果 |
|------|------|---------|------|
| PIPE-P | 0 | 02 三轮 FAIL→FAIL→`gate:PHENOM-PASS phenom=['g2']`（g2 hits=0）；g1/g3 hits=2；全链 01→02→02.5→03→04.5；02.5 gate:PASS 无 interrupt | ✅ |
| PIPE-A | 0 | 02 hits={'g1':2,'g2':2,'g3':2}；全链 exit 0；02.5 gate:PASS | ✅ |
| PIPE-D | 0 | 停在 02.5 arena interrupt（基线行为，resume 语义） | ✅ |
| p3 全场景 | 0 | `{'025-A':T,'025-B':F,'025-C':T,'025-D':T,'045-A':T,'045-B':F,'045-C':T,'045-D':T}` = HEAD 基线 | ✅ |
| p2 全场景 | 0 | 16 场景：02-C/02-D/02-E 全 PASS（新 fixture 无污染）；01-E 全量跑一次 False、单独复跑 2 次均 True=真 LLM 场景抖动（01 不过 02 检索，新 fixture 不在其路径），非稳定回归 | ✅ |

PIPE-P 02 阶段 trace 实录（phenom 闭环直接证据）：
```
search:hits={'g1': 2, 'g2': 0, 'g3': 2}
verify:covered=2/3 fail=['pending=g2']
gate:FAIL items=['pending=g2'] reworks=0
plan:inject-persistent reworks=1
... (reworks=2)
gate:PHENOM-PASS phenom=['g2']
```
02.5 收到 g2 status=phenomenological 后 gate:PASS 不 interrupt（L1+L2 联合契约兑现：
phenom 因子合法流到 03/04.5，未被当 missing-source 错误处理）。

## 验证边界（不硬造）
- L2（graph025 _parse_claims 白名单+prompt 枚举）作用于生产 LLM 路径，
  无确定性场景可验（FIXED 路径不过 _parse_claims，同 P6b-2 性质）。
- 01-E 抖动为已知非确定性（真 LLM 无 FORCE_FIXED），单独复跑 2 次 True 排除 fixture 归因。

## 执行记录
- sub deleg_b9e69b44：代码改动全部落地（20:48-20:53），死于写最终响应的复读循环
  （MTP 复读，非执行失败）；回执未及写，Lead 补落。
- sub 曾做"移走新 fixture 重跑 p2 02-C/D/E"对照实验（transcript 20:53），
  移走后又放回（当前磁盘=新 fixture 在场，p2 回归全 PASS 已确认）。

## 结论
P6b-fix 全链收口（L1 本次 + L2 b65072fc3）。phenom 因子契约端到端兑现：
02 搜索穷尽→PHENOM-PASS→bridge 保 status=phenomenological→02.5 不 interrupt→
全链 exit 0。PIPE-A 恢复干净 happy path。
