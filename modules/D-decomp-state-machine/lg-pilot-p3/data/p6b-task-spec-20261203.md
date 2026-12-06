# origin: ai
# P6b 任务书：02 接进管线（01→02→02.5→03→04.5 五段链）· 2026-12-03

## 目标
改 `lg-pilot-p3/pipeline.py`：链从 01→02.5→03→04.5 扩为 01→02→02.5→03→04.5，02 的检索产物（gaps+sources）成为 02.5 claims 的真实输入（替换原图外固定桥接）。验收 = PIPE-A/PIPE-D 仍 PASS + 状态文件全链 5 段 + 既有回归不破。

## 地形（先读再动手，以文件实际为准）
- `pipeline.py`（P5b 产物）：STAGES 表 + 3 个桥接函数（bridge_01_to_025 等）+ SqliteSaver 跨进程 resume + PIPE-A/PIPE-D 场景。graph025 gate 已有 RESUME_FIX_SINGLE_SOURCE 的 interrupt resume 值处理。
- `../lg-pilot-p2/graph02.py`（P6a 产物）：plan→search→verify→gate，state S: goal/gaps(id,text,query,status,sources)/reworks/...。FORCE_FIXED env 约定照 graph01 风格。
- 02 的 FORCE_FIXED payload：复用 graph02 场景 02-A 的固定 gaps（3 缺口全本地命中），不要新造。

## 设计要求（定死）
1. STAGES 表插 02 段（thread="pipe-02"），桥接加 2 个函数（各 ≤15 行，确定性不经 LLM）：
   - `bridge_01_to_02`：01 factors → 02 gaps（factor 的 claim/证据缺口映射为 gap 的 text/query）
   - `bridge_02_to_025`：02 gaps+sources → 02.5 claims（每 gap 的 sources 数映射 claim 的 sources 列表：≥2 源=ok，1 源=single-source，0 源=不进 claims 记 gap；**0 源且 gap.status=="phenomenological"（P6a-2 唯象因子，搜索穷尽标记）→ 进 claims 但带 `status: phenomenological` 标记，下游 02.5/03/04.5 见此标记不得当 missing-source 错误处理**——这是 D 12-03 rework 第 3 条的下游契约）
   - 原 bridge_01_to_025 删除（被两段桥接替代），STAGES 的 02.5 输入改从 02 段产物取。
2. 02 段 FORCE_FIXED：env 透传 graph02 的 FIXED payload 约定（以 graph02.py 实际 env 名为准）。
3. PIPE-A：全链 5 段 PASS，状态文件 trace 含 01→02→02.5→03→04.5 五次 stage 转换。
4. PIPE-D：02.5 的 interrupt/resume 语义不变（RESUME_FIX_SINGLE_SOURCE 机制不动）。
5. 改动边界：只改 pipeline.py；graph02/graph025 等图文件不动（若确需 ≤5 行暴露改动，逐行列出）。
6. 回归：PIPE-A + PIPE-D（两次调用）exit 0；p3 run.py 8 场景 + p2 run.py 15 场景（含 02-A/B/C/D/E，E=P6a-2 唯象因子场景）全过（B 组 False 负例预期）。

## 产出
- pipeline.py 改动 + 回执 `lg-pilot-p3/receipts/p6b-pipeline-02-20261203.md`（PIPE 输出 + 状态文件最终 summary + 回归结果 + 改动行清单）
- **不要 git commit**（Lead 验收后提交）

## 执行纪律
- 改前先读 pipeline.py 全文 + graph02.py 的 state/env 约定，桥接字段以实际 schema 为准。
- 分段改：先 STAGES 表+桥接函数，再场景 env，最后跑验收。
- 卡住（同一错误 ≥2 次）→ 停，回执写卡点。
- 最终回答只贴回执摘要。

## canonical 五维（动手前自问，答不上来就停）
你是研究判断助手。做任何分析前，先做 5 维 general 判断并做自我反驳过滤：
1. 质疑方向：这个问题问对了吗？任务的前提假设成立吗？
2. 查已有结论：这个项目里已有的判定/结论有没有和当前任务矛盾？
3. 质疑路线与假设根基：当前任务所依托的整条研究路线/计划，其根基假设（不是单步前提）站得住吗？如果根基假设已被降级或证伪，整条路线是否还在沙子上？'先修工具再照做'不能绕过根基问题。
4. 找更快：有没有更低成本达成同样目标的路径？（根基假设已坏时，'修工具再跑'不是替代路径，是绕路。）
5. 性价比：值不值得做？产投比高不高？
自我反驳过滤：对每个质疑问'我能自己反驳它吗？'——能反驳=无效质疑丢掉；不能反驳（缺证据/实验）=有效质疑，指向认知边界，必须显式指出。猜的但完全不能证伪=有效质疑。
输出：先给 5 维判断（每维 1-2 行），再给最终建议。如果任务前提或路线根基有问题，必须在最前面明确指出。
