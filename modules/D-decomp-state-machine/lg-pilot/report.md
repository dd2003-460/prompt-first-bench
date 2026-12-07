# origin: ai
# lg-pilot 单元 · report（补写 2026-12-08，抽自 research/lg-pilot-hypotheses.md 假设表证据列）

## 结论
1. **H1 成立**：探针 C 轨迹 `verify | gate:FAIL | challenge | search | verify | gate:PASS`，
   challenge×2，环真实转了一圈。→ `research/lg-pilot-hypotheses.md`（conf 0.9，一手轨迹）
2. **H2 成立**：探针 B SIGKILL 后重启，每节点恰好 1 次、trace_len=5、gate:PASS、
   ck_at_restart=3（kill 时确有 3 个 checkpoint 落盘，重启从断点续）。→ 同文件（conf 0.9）
3. **H3 成立**：A_PASS=True（正常跑通）+ C_PASS=True（环转），两项独立证据 → LG 环表达力成立。
   → 同文件（conf 0.85）
4. **H5 成立**：探针 C trace_len=9（含一轮返工）后正常终止，未失控。→ 同文件（conf 0.85）
5. **H4 弱验证**：三轮 A/B/C 全程 8787 无 429/超时/乱序，kill 后无孤儿请求；
   峰值 num_requests_running 未专门采样 → 单飞串行无竞态**未强证**。→ 同文件（conf 0.5）

## 数据
探针产物在本单元原位：`result-A/B/C.json`、`result-20261201.txt`、`data/`、`ckpt*.sqlite`。
任务书/假设跟踪：`research/lg-pilot-plan.md`、`research/lg-pilot-hypotheses.md`（module 级原位）。

## 素材缺口
H4 的并发峰值采样当时没做（假设表明示"弱验证"），无补测数据。
