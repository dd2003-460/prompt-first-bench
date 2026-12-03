# origin: ai
# P7b 任务书：pipeline while 化 + 回退捕获 + PIPE-E 场景 · 2026-12-03
# 依赖：P7a 收口（graph045 gate 已输出 repair_stage 信号）。P7a 没收口前不要动。
# 前置阅读：p7-task-spec-20261203.md 的 v2 补丁节（两探针实证+硬约束）+ 设计要求 3/4/5/6。

## 你要做的（只改 pipeline.py + run.py，不碰 graph045——那是 P7a 的产物）
1. **for 转 while**（pipeline.py ~126 行 `for i in range(start_i, len(STAGES))`）：
   手动管 i；每段 gate 检查处（~174 行 `if last != "gate:PASS": return 1` 之前）
   拦截回退信号：`vals.get("repair_stage")` 非 null 且 rollback 计数 < MAX_ROLLBACKS(=2)
   → `i = STAGES.index(repair_stage)` 重跑该段及后续；计数+1 随 ps 落盘
   （ps 是现有状态 dict，加 ps["rollbacks"]=n 即可，跨进程 resume 安全）。
   ≥MAX_ROLLBACKS → 打印 PIPE-ROLLBACK-CAP 并 return 1（硬顶防无限回退）。
2. **重跑输入复位（v2 硬约束，防 carryover 无限回退）**：
   回退重跑某段时，该段 inp lambda 构造的 dict 必须显式包含
   `repair_stage: None`（04.5 段）——探针 _probe_carryover.py 已证实 LangGraph
   重 invoke 会重置不在输入里的 channel，但显式复位是双保险且语义自文档化。
3. **注入一次性（PIPE-E 能否 PASS 的关键，Lead 已推演，务必照做）**：
   P7a 实际实现：graph045 gate 读 state 里的 `unverified_refs`（list）和
   `sources_map`（dict），非空→repair_stage。graph045 内部无 env var 注入逻辑。
   注入点在 pipeline 层：PIPE-E 场景给 pipeline 进程设
   INJECT_MISSING_VERIFICATION=1（os.environ），04.5 段 inp lambda 检查该
   env var → 设时传 `unverified_refs=["k2"]` 进 state，不设传 `[]`。
   回退后重跑 04.5 时，pipeline 在捕获回退的瞬间
   `os.environ.pop("INJECT_MISSING_VERIFICATION", None)`（一次性语义），
   后续重跑 inp lambda 读到空 → unverified_refs=[] → gate:PASS。
   这是最简方案：graph045 不动，注入完全在 pipeline inp lambda + env var。
4. **PIPE-E 场景**（run.py 或 pipeline.py 场景表，照 PIPE-D 模式）：
   env 叠加 INJECT_MISSING_VERIFICATION=1，其余沿用 PIPE-A 的确定性配置
   （各段 FORCE_FIXED，RETRIEVE_OFFLINE=1，秒级）。
   断言：exit 0 + 状态文件/输出 JSON 的 trace 含 04.5→03 回退转换
   （rollback 计数=1）+ 末段 gate:PASS。
5. **改动边界**：pipeline.py（while 化+回退捕获+注入 pop ≤30 行）+ run.py 场景（≤15 行）。
   graph01/02/025/03/045 不动。

## 验收
1. PIPE-E exit 0，trace 含回退转换（04.5→03→04.5）+ 末 gate:PASS。
2. 回归：PIPE-A + PIPE-D + PIPE-E 三场景 exit 0；p3 run.py 全场景
   （045-A 必须仍 PASS=P7a 无注入时行为不变）；p2 全量 15 场景
   （前台 ≥600s，后台 harness 撕进程组假失败）。
3. 回执 `lg-pilot-p3/receipts/p7-rollback-edge-20261203.md`
   （P7a 部分已写的追加 P7b 节）：PIPE-E 输出原文 + 状态文件 trace +
   回归结果 + 改动行清单。
4. 不要 git commit（Lead 验收后提交）。

## 执行纪律（硬性，前两轮 sub 死于违反）
- 第一个 tool call 读 pipeline.py 100-180 行 + P7a 改后的 graph045 gate（±30 行）
  确认 repair_stage 字段名与注入点实际形态（以磁盘为准，行号可能漂）。
- 顺序：while 化 → 回退捕获+注入 pop → PIPE-E 场景 → 跑 PIPE-E → 跑回归。
  每步改完立即跑对应场景，不要攒。
- 每步 think ≤3 行；禁止输出 >3 行的纯分析响应（分析写进代码注释或回执）。
- 卡住（同错 ≥2 次）→ 停，回执写卡点。最终回答只贴回执摘要 ≤10 行。
