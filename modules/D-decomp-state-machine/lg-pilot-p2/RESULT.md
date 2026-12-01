# LG Pilot P2 — Stage 01 & 03 八场景验收

## 结论
**8/8 PASS。** Stage 01（目标分解）与 Stage 03（行动分解）两张 LangGraph 子图在真实负载下全部通过验收。LG 配当 1-loop 执行骨架的结论在 01/03 两阶段成立。

## 图结构（两图同构）
```
gen(LLM) ──► check(确定性) ──► gate(确定性) ──┬─► END
   ▲                                          │
   └────────────── gate:FAIL 环转 ◄───────────┘
```
- **gen**（decompose / step-gen）：唯一 LLM 节点，只生成，不校验。
- **check**（ortho-check / dep-check）：纯确定性。校验+清洗+写产物+算零进展 delta。
- **gate**：纯确定性裁决。三层停止（LLM 动态判 / 零进展护栏 / 硬上限 6）。

## 八场景判定
| 场景 | 判定 | 关键证据 |
|------|------|----------|
| 01-A 正常 | PASS | gate:PASS, reworks=0, 4 因素各 1 section |
| 01-B 崩溃续跑 | PASS | killed=True, ck_at_restart=3, dup=[]（无重复执行） |
| 01-C 环转 | PASS | gate_FAILs=1, reworks=1（首轮 FAIL→返工→PASS） |
| 01-D 中断 | PASS | interrupt=换基判断, next=['gate'] |
| 03-A 正常 | PASS | gate:PASS, reworks=0, 4 步骤各 1 section |
| 03-B 崩溃续跑 | PASS | killed=True, ck_at_restart=3, dup=[] |
| 03-C 环转 | PASS | gate_FAILs=1, reworks=1 |
| 03-D 中断 | PASS | interrupt=user 步骤需确认, next=['gate'] |

## 关键设计决策（验收时发现的 bug 及修复）
**生成节点不校验**：初版 gen 节点在放入 state 前就调用 `_validate_*` 清洗，导致注入的脏数据（重复因素/悬空依赖）在校验节点之前被清掉，环转永不触发。修复：gen 只放原始数据，校验+清洗+delta 全部归确定性 check 节点。这正是"LLM 生成、确定性节点校验"的设计意图——校验必须在生成之后、独立于生成。

## 工程要点（沿用 phase2 验证过的模式）
- **kill 时机**：轮询产物 section 出现（= kill 落在确定性节点写盘窗口），不按墙钟。NODE_SLEEP=2.0 拉开窗口。
- **崩溃续跑**：SqliteSaver checkpoint，resume 时按 thread_id 读回 state，dup=[] 证明无节点重复执行。
- **幂等写入**：产物 section 按 `## [id]` 去重，重跑不叠加。
- **三层停止**：① LLM `continue\tno\t理由` 自判（gate:END-STOP reason=llm-stop）② 零进展护栏（连续 2 轮 delta==0 → gate:END-STOP reason=zero-progress）③ 硬上限 reworks<6（gate:END-CAP）。

## 产物
- `graph01.py` / `graph03.py`：两张子图
- `worker.py`：跑到终态/崩溃 resume，落盘终态 JSON
- `run.py`：八场景 driver（A 正常/B 崩溃/C 环转/D 中断）
- `result-p2.json`：八场景判定 + 轨迹
- `output/`：八份分解/行动产物（A/B/C 各 4 section，D 各 5 section 含注入项）
