# origin: ai
# lg-pilot-phase2 单元 · design（补写 2026-12-08）

## 控制变量
| 变量 | 取值 | 说明 |
|---|---|---|
| 场景 | A=正常 END / B=崩溃续跑 / C=环转 / D=中断 | 四场景，`run.py [A|B|C|D]` 驱动 |
| 图 | `graph.py`（真实工作负载版，区别于 pilot 玩具图） | 复用 p2 经验 |
| 状态后端 | SqliteSaver（with 上下文管理） | 跨进程 resume 已修（继承 p3 教训） |
| 崩溃注入 | 按 checkpoint 数 >=3 触发 kill（不按墙钟） | 全新库缺表容错 |
| LLM | 27b 本地；8787 单飞：子进程内节点串行，每节点 ≤1 次 LLM 调用 | 防端口争抢 |

## 操作化
- `run.py`：四场景驱动器（driver 经验 3 条写在 docstring：终态用 `app.get_state().values`、SqliteSaver 必须 with、kill 按 ckpt 数）
- 终态判定不信 `app.invoke` 返回值（此版本返回初始输入/中断载荷）
- 每场景产物 `result-X.json` + 预算笔记 `research-notes/budget-*.md`（control/crash/cycle/interrupt 各一）
- 汇总 `data/RESULT.md`

## 素材缺口
- D 场景最终判定未读全文（此前标 [待核验]），本 design 只登记机制不补判定值。
