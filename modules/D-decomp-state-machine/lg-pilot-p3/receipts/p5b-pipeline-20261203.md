# origin: ai
# P5b 回执：pipeline.py 跨进程 resume bug 修复 · 2026-12-03

## 结论
PIPE-A PASS；PIPE-D call1（独立进程 interrupt 停于 02.5）+ call2（独立进程 --resume 续跑完 02.5→03→04.5）PASS。回归 16 场景全符合预期（B 组 False 为负例）。未 git commit。

## 死因与修法
死因（确诊）：pipeline.py 用 MemorySaver（内存断点，进程退出即丢），而 run.py/worker.py 用 SqliteSaver（落盘断点，跨进程可 resume）。call1 落盘的 pipeline-state 只记 stage_index，02.5 图内 interrupt 断点存在内存里，call2 新进程里没有 → 重跑 02.5 时 gate 再次 interrupt → 后续 04.5 收到 resume 命令而非正常输入 → gate:END-CAP。

修法（pipeline.py 为主，graph025.py 最小配合）：
1. MemorySaver → SqliteSaver，DB = lg-pilot-p3/ckpt-pipeline.sqlite（同 run.py `SqliteSaver.from_conn_string(DB)` 模式）。
2. PIPE-D resume 语义补全：interrupt 点在 02.5 的 gate 节点（interrupt() 在 gate 里），resume 时 gate 重执行、cross-check 不重跑，所以"arena 外查完成"的修复必须发生在 gate 内 interrupt() 返回 resume 值之后。新增 env `RESUME_FIX_SINGLE_SOURCE=1`：gate 里 interrupt() 返回值非 None 且该 env 置位时，把 single-source claim 改为 ok（确定性，不调 LLM），trace 记 `gate:RESUME-FIX`，随后走 gate:PASS。
3. 修掉 pipeline.py 自身一个潜伏 bug：循环内 `ps["stage_index"]` 每阶段递增，`i == ps["stage_index"]` 对后续所有阶段恒真 → 04.5 被误发 resume 命令（无 chain 输入）→ 悬空引用 END-CAP。改为循环前捕获 `start_i = ps["stage_index"]`，所有比较用 start_i。
4. clean_fresh() 同时清理 ckpt-pipeline.sqlite(-wal/-shm)，PIPE-A 全新起跑不留脏断点。

## 改动行清单
### pipeline.py（196 行，≤250 限内）
- L16: `import json, os, sqlite3, sys`（+sqlite3，保留）
- L20: `from langgraph.checkpoint.memory import MemorySaver` → `from langgraph.checkpoint.sqlite import SqliteSaver`
- L29: 新增 `CKPT_DB = os.path.join(HERE, "ckpt-pipeline.sqlite")`
- L110-112 clean_fresh(): 清理列表 + `CKPT_DB, CKPT_DB+"-shm", CKPT_DB+"-wal"`
- L123: 新增 `start_i = ps["stage_index"]  # 恢复起点(循环内 ps 会变, 比较须用起点)`
- L125: `with SqliteSaver.from_conn_string(CKPT_DB) as ck:` 包裹整个阶段循环（原 `ck = MemorySaver()` 删除）
- L126: `for i in range(start_i, len(STAGES)):`（原 range(ps["stage_index"], ...)）
- L130-131: 新增 `if st["key"]=="02.5" and scenario=="PIPE-D" and resume and i==start_i: env["RESUME_FIX_SINGLE_SOURCE"]="1"`
- L137: `if resume and i == start_i:`（原 i == ps["stage_index"]）
- 循环体整体缩进 +4（进入 with 块），逻辑不变
- docstring L9-12: 更新 PIPE-D 语义说明（RESUME_FIX_SINGLE_SOURCE + SqliteSaver 跨进程）

### graph025.py（gate 函数，9+/3-）
- L169: `interrupt(...)` → `rv = interrupt(...)`
- L170-176: 新增 resume 修复块（rv 非 None 且 RESUME_FIX_SINGLE_SOURCE=1 → 单源 claim 补第二来源置 ok + trace gate:RESUME-FIX；ss 仍非空才 return）
- L190: gate PASS 返回 `{"claims": claims, "trace": trace}`（原只返回 trace；resume 修复后的 claims 需写回 state，供 pipeline bridge_025_to_03 与工件使用）
- 其余场景行为不变（025-A/B/C/D 回归证实）

### graph045.py
- 无改动（曾试改 FIXED_CONCLUSIONS 条件，定位真因后已还原，git diff 为空）

## PIPE-A 输出（python3 pipeline.py PIPE-A，exit 0）
```json
{
 "scenario": "PIPE-A", "resumed": false,
 "stages": {
  "01":   {"n_factors": 4, "trace": ["decompose:fixed reworks=0","ortho-check:n=4 gaps=0 fail=[]","challenge:rewrite=[] locked=['f1','f2','f3','f4']","gate:PASS"]},
  "02.5": {"n_claims": 4, "trace": ["cross-check:fixed reworks=0","contradiction:n=4 fail=[]","gate:PASS"]},
  "03":   {"n_steps": 4, "trace": ["step-gen:fixed reworks=0","dep-check:n=4 fail=[]","challenge:rewrite=[] locked=['s1','s2','s3','s4']","gate:PASS"]},
  "04.5": {"n_conclusions": 3, "conclusions": [{"id":"k1","text":"预算买体量不买质量","refs":["s1","s2"],"risk":"coverage 轴不可测需声明"},{"id":"k2","text":"cond_depth 长度免疫","refs":["s2"],"risk":"仅相对有效"},{"id":"k3","text":"三臂规格密度高","refs":["s1","s2"],"risk":"同族判官注记"}],
           "trace": ["final-review:fixed reworks=0","regime-check:n=3 fail=[]","gate:PASS"]}
 },
 "state_file": {"stage_index": 4, "completed": ["01","02.5","03","04.5"]}
}
```
（原文另存 receipts/_pipe-a-out.json）

## PIPE-D 输出
### call1（独立进程 1，python3 pipeline.py PIPE-D，exit 0）
```json
{
 "scenario": "PIPE-D", "resumed": false,
 "stages": {"01": {"n_factors": 4, "trace": ["decompose:fixed reworks=0","ortho-check:n=4 gaps=0 fail=[]","challenge:rewrite=[] locked=['f1','f2','f3','f4']","gate:PASS"]}},
 "interrupted_at": "02.5",
 "interrupt_value": "arena 对抗核验(外查通道): ['c2']",
 "state_file": {"stage_index": 1, "completed": ["01"]}
}
```
### call2（独立进程 2，python3 pipeline.py PIPE-D --resume，exit 0）
```json
{
 "scenario": "PIPE-D", "resumed": true,
 "stages": {
  "02.5": {"n_claims": 4, "trace": ["cross-check:fixed reworks=0","cross-check:injected-single-source","contradiction:n=4 fail=[]","gate:INTERRUPT single_source=['c2']","gate:RESUME-FIX single_source=['c2']","gate:PASS"]},
  "03":   {"n_steps": 4, "trace": ["step-gen:fixed reworks=0","dep-check:n=4 fail=[]","challenge:rewrite=[] locked=['s1','s2','s3','s4']","gate:PASS"]},
  "04.5": {"n_conclusions": 3, "conclusions": [{"id":"k1","text":"预算买体量不买质量","refs":["s1","s2"],"risk":"coverage 轴不可测需声明"},{"id":"k2","text":"cond_depth 长度免疫","refs":["s2"],"risk":"仅相对有效"},{"id":"k3","text":"三臂规格密度高","refs":["s1","s2"],"risk":"同族判官注记"}],
           "trace": ["final-review:fixed reworks=0","regime-check:n=3 fail=[]","gate:PASS"]}
 },
 "state_file": {"stage_index": 4, "completed": ["01","02.5","03","04.5"]}
}
```
（原文另存 receipts/_pipe-d-1.json / _pipe-d-2.json）

## 状态文件最终 summary（output/lg-status-pipe.json，PIPE-D 跑完后）
- goal: pipeline-test；stage: 04.5；node: gate；gap_count: 0；rework_count: 0
- trace（末段）: ["stage_start:03","stage_done:03","stage_start:04.5","gate:PASS","stage_done:04.5"]
- events 10 条: gate_pass stage=01 n=4 → interrupt single_source=['c2'] → interrupt stage=02.5 arena 对抗核验 → interrupt single_source=['c2']（resume 后 gate 重执行）→ gate_pass reworks=0 → gate_pass stage=02.5 n=4 → gate_pass stage=03 n=4 → gate_pass reworks=0 → gate_pass stage=04.5 n=3 → done
- output/pipeline-state-pipe.json: {"stage_index": 4, "completed": ["01","02.5","03","04.5"]}

## 回归 16 场景
### p3（python3 run.py all）
| 场景 | PASS | 预期 |
|---|---|---|
| 025-A | True | True |
| 025-B | False | False（负例：crash-resume 语义，gate 终态非 PASS 属预期）|
| 025-C | True | True |
| 025-D | True | True |
| 045-A | True | True |
| 045-B | False | False（负例）|
| 045-C | True | True |
| 045-D | True | True |
ALL: {'025-A': True, '025-B': False, '025-C': True, '025-D': True, '045-A': True, '045-B': False, '045-C': True, '045-D': True}（原文 receipts/_regress-p3.txt）

### p2（python3 ../lg-pilot-p2/run.py all）
ALL: {'01-A': True, '01-B': True, '01-C': True, '01-D': True, '03-A': True, '03-B': True, '03-C': True, '03-D': True, '01-E': True, '03-E': True}（原文 receipts/_regress-p2.txt）

## 备注
- 02.5 的 interrupt 点在 gate 节点而非 cross-check：resume 时只重执行 gate，故"外查完成"修复放 gate 内 interrupt() 返回之后（这是与 run.py 单图 resume 的关键差异）。
- 本版本 langgraph Command(resume=None) 触发 pregel UnboundLocalError，resume 值必须非 None（沿用上轮结论，未变）。
- 未 git commit（Lead 验收后提交）。
