# LG Pilot P3 — Stage 02.5 & 04.5 八场景验收

## 结论
**8/8 PASS。** Stage 02.5（交叉核验）与 Stage 04.5（最终复核）两张 LangGraph 子图在真实负载下全部通过验收。LG 配当 1-loop 执行骨架的结论扩展到复核门两阶段（reviewer 模式成立）。

## 图结构（两图同构，reviewer 模式）
```
review(LLM) ──► check(确定性) ──► gate(确定性) ──┬─► END
   ▲                                             │
   └────────────── gate:FAIL 环转 ◄──────────────┘
```
与 P2 生成模式的差异：LLM 节点是 **reviewer**（判证据充分性/引用有效性），不是生成器。确定性节点核的是**引用完整性**（悬空引用=失败），不是内容质量。

- **02.5**：cross-check(LLM 判每条主张 ok/contradiction/single-source) → contradiction(确定性：id 一一对应、矛盾必有解释) → gate(single-source→interrupt 走 arena 外查；矛盾未解释→环转)
- **04.5**：final-review(LLM 反方复核每条结论的证据支持度) → regime-check(确定性：refs 非空、引用段落标记必须在工件中存在、风险非空) → gate(regime 突变→interrupt 等 D；悬空引用→环转)

## 八场景判定
| 场景 | 判定 | 关键证据 |
|------|------|----------|
| 025-A 正常 | PASS | gate:PASS, reworks=0, 3 主张各 1 section |
| 025-B 崩溃续跑 | PASS | killed=True, ck_at_restart=3, dup=[] |
| 025-C 环转 | PASS | gate_FAILs=1, reworks=1（注入矛盾无解释→FAIL→返工→PASS） |
| 025-D 中断 | PASS | interrupt="arena 对抗核验(外查通道): ['c2']", next=['gate'] |
| 045-A 正常 | PASS | gate:PASS, reworks=0, 3 结论各 1 section |
| 045-B 崩溃续跑 | PASS | killed=True, ck_at_restart=3, dup=[] |
| 045-C 环转 | PASS | gate_FAILs=1, reworks=1（注入悬空引用 §9→FAIL→返工→PASS） |
| 045-D 中断 | PASS | interrupt="regime 突变/换基判断(不可逆, 等 D)", next=['gate'] |

## 已知语义（非 bug，验收判据不受影响）
**interrupt() 抛出时节点返回值不提交**：D 场景 trace 缺 `gate:INTERRUPT` 条目（append 在 interrupt 调用前，但 interrupt 抛异常使节点返回的 trace 不写入 checkpoint）。验收判据用的是 `get_state().interrupts` 载荷（interrupt 值本身独立于节点返回值提交），成立。P2 的 D 场景同样表现，行为一致。

## 工程要点（沿用 P2 验证过的模式）
- **生成节点不校验**（P2 经验直接套用）：review 节点只放原始判定，校验+清洗+delta 归确定性 check 节点。
- **kill 时机**：轮询产物 section 出现（落确定性节点写盘窗口），NODE_SLEEP=2.0 拉开窗口。
- **崩溃续跑**：SqliteSaver，resume 按 thread_id 读回，dup=[] 无重复执行。
- **三层停止**：LLM `continue\tno\t理由` 自判 / 零进展护栏（连续 2 轮 delta==0）/ 硬上限 6。
- **fixture 固定输入**：EVIDENCE_FILE/CHAIN_FILE 指向 fixtures/ 下固定样例（3 主张/3 结论），FORCE_FIXED 模式下 review 节点走确定性解析路径，验收测的是图机制（环转/崩溃/中断）而非 LLM 输出质量。

## 产物
- `graph025.py` / `graph045.py`：两张 reviewer 模式子图
- `worker.py` / `run.py`：终态落盘 + 八场景 driver
- `fixtures/evidence.md` / `fixtures/chain.md`：固定输入样例
- `result-p3.json`：八场景判定 + 轨迹
- `output/`：八份核验/复核产物（各 3 section）
