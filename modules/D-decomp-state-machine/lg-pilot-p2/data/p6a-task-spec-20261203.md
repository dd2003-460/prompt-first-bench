# origin: ai
# P6a 任务书：02 搜索子图上图（graph02.py 本体 + 4 场景）· 2026-12-03

## 目标
新文件 `lg-pilot-p2/graph02.py`：02 信息调研阶段上图（plan → search → verify → gate，带环）。验收 = 4 个确定性场景跑通 + 既有 p2 场景回归不破。**本任务不碰 pipeline.py**（P6b 单独做管线接入）。

## 地形（先读再动手，以文件实际为准）
- 参考图：`lg-pilot-p2/graph01.py`（同目录同骨架：work→verify→gate 带环 + FORCE_FIXED env + interrupt）。graph02 的结构完全仿它，只换阶段语义。
- runner 模式：`lg-pilot-p2/run.py`（4 场景 A 正常/B 崩溃续跑/C 环转/D 中断 + SqliteSaver 落盘断点 + worker.py 子进程崩溃注入）。graph02 的场景加进同一个 run.py（SCENARIOS 表加 02-A/B/C/D 四行）。
- 02 的节点语义（roadmap §1 映射表 02 行，lg-pilot-p2 上级目录 research/lg-migration-roadmap.md）：
  - **plan**（LLM 节点，FORCE_FIXED 下=固定 payload）：拟缺口清单 + 每个缺口的检索词
  - **search**（确定性节点）：真 rg 本地检索（fixture 语料，见下），每个缺口产出命中来源
  - **verify**（确定性节点）：笔记覆盖核对——每个缺口是否被至少一个来源覆盖（命中数≥1 即 covered，否则 pending）
  - **gate**（确定性节点）：全 covered → PASS；有 pending → 回 plan（rework ≤2，护栏同 graph01：MAX_REWORKS=6 硬顶 + 零进展 2 轮强停）；缺口标 external 且本地零命中 → interrupt（外查通道，arena 兜底）
- **fixture 语料**：`lg-pilot-p2/fixtures/` 下建 3-4 个小 md 文件（每个 ≤10 行，内容=若干已知事实句子，含中英关键词）。FORCE_FIXED 的检索词必须真实命中这些文件（rg 实跑，不是假装命中）。fixture 文件内容写死在任务书附录，不要自己编。

## 设计要求（定死）
1. 状态 schema 仿 graph01 的 S（TypedDict, total=False），键：goal / gaps(List[dict: id, text, query, status, sources]) / reworks / last_fill_delta / zero_progress_count / trace。
2. FORCE_FIXED=1 时 plan 节点直接用固定 payload（FIXED_GAPS env 或模块常量），不调 LLM；search 节点真跑 `rg -l` 扫 fixtures/（subprocess，超时 5s）；verify/gate 纯确定性。
3. 4 场景（env 注入模式照抄 run.py 既有风格）：
   - `02-A`：3 缺口全本地命中 → gate PASS
   - `02-B`：search 节点 NODE_SLEEP=2.0 窗口 kill → 续跑完（崩溃续跑，SqliteSaver 断点）
   - `02-C`：INJECT_PENDING=1 首轮 1 缺口零命中 → 回 plan（rework 后换检索词命中）→ PASS（环转收敛）
   - `02-D`：INJECT_EXTERNAL=1 某缺口标 external 且零命中 → interrupt 停（外查通道）
4. 状态视图接线：仿 lg-pilot-p3/graph025.py 的 `_sw()` 模式（懒加载 import lg_status.StatusWriter，路径 output/lg-status-$ARTIFACT_SLUG.json，GOAL 取 env）。lg_status.py 在 lg-pilot-p3/，用 sys.path 或相对导入拿到（import 方式自己定，但要保证 p2 目录下能跑）。
5. 改动边界：新增 graph02.py（≤220 行）+ fixtures/（4 文件）+ run.py 加 4 场景行（≤15 行）。graph01/graph03/worker.py 不动。
6. 回归：`python3 run.py` 原有 10 场景（01-A/B/C/D/E + 03-A/B/C/D/E）全过 + 新增 02-A/B/C/D 全过（B 组 False 是负例预期，其余 True）。

## 执行纪律
- 大文件分段写：graph02.py 先骨架（imports/schema/四节点空壳+build_graph）再逐函数补，fixtures 先建。
- 最终回答只贴回执摘要：4 场景结果 + 回归 14 场景结果 + rg 实跑证据（02-A 的命中输出原文）。
- 回执落 `lg-pilot-p2/receipts/p6a-graph02-20261203.md`。**不要 git commit**（Lead 验收后提交）。
- 卡住（同一错误 ≥2 次）→ 停，回执写卡点，不要硬凑。

## 附录：fixture 语料（写死，照抄）
`fixtures/roofline-notes.md`：
```
# Roofline notes
Arithmetic intensity (AI) = FLOPs / bytes moved.
Roofline knee: AI_knee = peak_FLOPS / bandwidth.
Below the knee the kernel is memory-bound; above it compute-bound.
MFU = achieved_FLOPs / (peak_FLOPS * wall_time).
```
`fixtures/ncu-counters.md`：
```
# NCU counter notes
sm__throughput.avg.pct_of_peak_sustained_elapsed: SM utilization.
dram__throughput.avg.pct_of_peak_sustained_elapsed: HBM bandwidth utilization.
launch__latency: kernel launch gap proxy.
tc__inst_issued: tensor core issue rate.
```
`fixtures/bandwidth-model.md`：
```
# Bandwidth model
HBM3 effective bandwidth = pins * rate / 8 * efficiency.
Bytes per element = dtype_bits / 8.
Total bytes moved = sum over tensors of (elements * bytes_per_element * passes).
```
`fixtures/cost-factors.md`：
```
# Cost factors
Total cost = energy_per_token * tokens + amortized_capex.
Energy per token = power_draw * wall_time / tokens.
Power draw = TDP * utilization_factor.
```
