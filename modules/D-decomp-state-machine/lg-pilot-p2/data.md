# origin: ai
# lg-pilot-p2 单元 · data（补写 2026-12-08）

## 原位产物（本单元目录下，不搬迁）
| 组 | 文件 | 角色 |
|---|---|---|
| 图本体 | `graph01.py` / `graph01_{helpers,nodes,schema}.py` / `graph02.py` / `graph03.py` | graph01=基础带环图（P9b 重构后 189 行）；graph02=02 搜索子图；graph03 变体 |
| 驱动 | `run.py` / `worker.py` / `to-official-run.py` / `bare-baseline.py` | 各场景驱动器 + 裸基线对照 |
| 检索 | `retrieve.py` / `retriever.py` | gap_retrieve 三段管线（本单元引入） |
| 判分 | `gold-scorer.py` | leaf_coverage 机械层打分 |
| 日志 | `journal-*.jsonl`（约 30 份） | 各实验轨迹：p2-01(A-H)/p2-02/p2-03/exp-biggoal*/diag/q2/q4 等 |
| 结果 | `result-*.json`（约 15 份） | biggoal/targeted/chall/complex/live/p2/real 等场景判定 |
| 检查点 | `ckpt-*.sqlite` ×19 + shm/wal | LangGraph 状态快照（biggoal 系列为主） |
| 回执 | `receipts/` | 各阶段验收回执（含 P9b 并发写事故 mtime+md5 证据） |
| 夹具 | `fixtures/` / `data/` / `output/` | 题面夹具 / 中间数据 / 输出 |
| 原料 | `_challenge_raw_0.txt` | challenge 节点原始输出样例 |

## 关联（module 级原位）
- `../research/lg-pilot-p2-task*.md`：任务书（p2 系列）
- 并发写事故证据：`receipts/p9-refactor-20261203.md` §5（一手 mtime+md5）

## 素材缺口
- journal/result 数量按 ls 清点（30/15/19），逐份内容未全读，只核了头部代表样本。
