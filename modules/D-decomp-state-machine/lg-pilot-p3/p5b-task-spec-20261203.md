# origin: ai
# P5b 任务书：全管线串联（01→02.5→03→04.5）· 2026-12-03

## 目标
新文件 `lg-pilot-p3/pipeline.py`：把 4 张已上图的阶段图按 01 → 02.5 → 03 → 04.5 顺序串成一条链（02 搜索、04 执行按 roadmap 设计留在图外，不进链）。验收 = 两个确定性场景跑通 + 单一状态文件全程可见 + 既有 8 场景回归不破。

## 地形（先读这些再动手）
- 图文件：`../lg-pilot-p2/graph01.py`（state S: goal/factors/gaps/reworks/...）、`graph025.py`（claims/fail_items/...）、`../lg-pilot-p2/graph03.py`（evidence/steps/...）、`graph045.py`（conclusions/fail_items/...）。**每张图的入口节点、状态键、FORCE_FIXED env 约定以文件实际内容为准，不要凭本任务书的转述猜**。
- 现有 runner：`run.py`（p3，8 场景）和 `../lg-pilot-p2/run.py`（8 场景）——interrupt/resume 的既有写法照抄它们的模式（MemorySaver + thread + resume）。
- 状态 writer：`lg_status.py`（P5a 产物，`StatusWriter(goal, path)`，方法 `update(stage,node,gap_count,rework_count,trace_line)` 和 `event(kind,detail)`）。graph025/graph045 内部已接线（`_sw()`，路径 = `output/lg-status-$ARTIFACT_SLUG.json`，GOAL 取 env）。graph01/graph03 **没有**内部接线——pipeline 层自己补（见下）。

## 设计要求（定死，不要发挥）
1. **单一状态文件**：pipeline 全程用 `GOAL=pipeline-test`、`ARTIFACT_SLUG=pipe` → 所有图写同一个 `output/lg-status-pipe.json`。02.5/04.5 的内部 `_sw()` 自动生效；01/03 由 pipeline.py 在每阶段前后调 `StatusWriter.update(...)` + `.event("stage_start"/"stage_done", ...)` 补写。
2. **阶段桥接**（读各图实际 schema 后定映射，确定性、不经 LLM）：
   - 01 输出 factors → 02.5 输入 claims（factor 的 evidence/claim 字段映射到 claim 的 id/text/sources，单源/双源按实际字段定）
   - 02.5 输出通过核验的 claims → 03 输入 evidence（拼成文本或按 graph03 入口要求的结构）
   - 03 输出 steps → 04.5 输入 conclusions（step 的产出/结论字段映射）
   - 映射函数集中在 pipeline.py 顶部（`bridge_01_to_025` 等 3 个小函数），每函数 ≤15 行。
3. **FORCE_FIXED 模式**：每个阶段沿用各图既有的 FORCE_FIXED=1 + FIXED_* env 约定（确定性 payload，不调 LLM）。pipeline 场景的 4 组 payload 放 pipeline.py 顶部常量。
4. **resume 语义**：`output/pipeline-state-pipe.json` 记 `{stage_index, completed:[...]}`。PIPE-D 场景：02.5 注入 single_source → interrupt 停 → pipeline 落盘状态 → 再次调用 pipeline（resume 参数）→ 从 02.5 的 interrupt 恢复，继续 03 → 04.5 跑完。
5. **场景**（加进 pipeline.py 自带的小 runner 或 run.py，二选一，倾向 pipeline.py 自带 `--scenario PIPE-A|PIPE-D`）：
   - `PIPE-A`：4 阶段全 PASS，状态文件 trace 能看到 01→02.5→03→04.5 四次 stage 转换
   - `PIPE-D`：02.5 interrupt → resume → 全链跑完
6. **改动边界**：只新增 pipeline.py；graph 文件如需为桥接加最小暴露（如导出编译好的 graph 函数），每张 ≤5 行且逐行列出。worker.py/lg_status.py 不动。
7. **回归**：`python3 run.py`（p3，8 场景）和 `python3 ../lg-pilot-p2/run.py`（8 场景）全过，结果与改前一致（B 组 False 是负例预期）。

## 产出
- `lg-pilot-p3/pipeline.py`（≤250 行）
- 回执 `lg-pilot-p3/receipts/p5b-pipeline-20261203.md`：PIPE-A/PIPE-D 输出原文 + 状态文件最终内容 + 回归 16 场景结果 + 对 graph 文件的每行改动清单
- **不要 git commit**（Lead 验收后提交）

## 执行纪律
- 大文件分段写（pipeline.py 先骨架再逐函数补），最终回答只贴回执摘要，不贴文件全文。
- 桥接映射读 schema 后如果和本任务书的转述不一致，**以文件实际为准**并在回执里注明差异。
- 卡住（同一错误 ≥2 次）→ 停，回执写卡点，不要硬凑。
