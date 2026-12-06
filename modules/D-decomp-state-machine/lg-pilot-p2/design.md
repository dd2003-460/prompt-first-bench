# origin: ai
# P9a 任务书：gap_retrieve 闭环接线 + 01-F 场景（幽灵功能激活）· 2026-12-03
# 依赖：P7 收口（P7 在改 lg-pilot-p3 的 pipeline.py/graph045.py/run.py，本任务只动
#       lg-pilot-p2 的 worker.py + run.py，文件不重叠，理论上可并行；但回归会共用
#       ckpt.sqlite，P7 在跑期间不要跑 p3 回归，p2 回归可跑）。

## 背景（Lead 一手核，非猜测）
graph01.py 的 gap_retrieve 闭环（节点+gate RETRIEVE 分支+route 边+5 级引擎 retriever.retrieve）
已在磁盘，但从未被激活：
1. worker.py:29 graph01 分支初始 inp 缺 evidence/retrieved_gaps/ext_zero_gaps 三字段
   （TypedDict total=False 不崩，但 gap_retrieve 读 state.get 恒拿默认值→none-todo/disabled）
2. run.py 无任何 GAP_RETRIEVE=1 场景（01-A/B/C/D/E 全关）
3. 注入机制已存在（graph01.py:258-264）：INJECT_LOCAL_GAP=1 注入
   {id:"gl", text:"Roofline 拐点公式未在因子树覆盖", query:"roofline knee", kind:"local"}
   ——query 指向 fixtures 已有词，offline 必命中，01-F 场景不需要新写注入逻辑。

## 改动（定死）
1. **worker.py:29**：graph01 分支 inp 补三字段：
   `{"goal":GOAL, "evidence":os.environ.get("EVIDENCE",""), "retrieved_gaps":[], "ext_zero_gaps":[], "trace":[], "reworks":0, "factors":[], "gaps":[]}`
   （evidence 从 EVIDENCE env 取，默认空串；其他两字段空列表。不改 else 分支。）
2. **run.py**：加 01-F 场景（照 01-A 模式）：
   `env={"FORCE_FIXED":"1","FIXED_FACTORS":FF,"INJECT_LOCAL_GAP":"1","GAP_RETRIEVE":"1","RETRIEVE_OFFLINE":"1","ARTIFACT_SLUG":"f-gapretrieve"}`
   判定分支（照 01-E 的硬判定模式，置于通用 -E 软判定前）：
   - trace 含 `gap_retrieve:did=['gl']`（或 did 含 gl）且 hits 非零
   - evidence 非空（state 里 evidence 字段含检索片段）
   - 末行 gate:PASS（闭环收敛，不无限 RETRIEVE——retrieved_gaps 去重保证 gl 只检索一次）
   - 全程 ≤2 轮 reworks（注入 gap 检索后不产生新 gap，应 1 轮收敛）
3. **graph01.py 不动**（Lead 已核：闭环代码完整，gate RETRIEVE 分支+route+去重护栏都在）。

## 验收
1. `python3 run.py 01-F` PASS（秒级，全确定性：FORCE_FIXED+offline）。
2. 回归：01-A/B/C/D 四场景全 PASS（GAP_RETRIEVE 关=逐字节不变；01-E 是真 LLM ~105s，
   可选跑，前台 ≥600s 全量也可）。
3. 回执 `lg-pilot-p2/receipts/p9a-gap-retrieve-20261203.md`：
   改动 diff + 01-F trace 原文 + 回归结果表 + 一行结论（闭环激活与否）。
4. 不要 git commit（Lead 验收后提交）。

## 已知边界（回执注明，不硬修）
- LLM 路径产的 gap 无 query 字段（_parse_factors 只产 id/text/kind），gap_retrieve 用
  g.get("query") or g.get("text","") 兜底=text 检索——生产路径检索质量取决于 text 质量，
  属设计现状非本任务范围。
- pipeline.py 01 阶段 inp（lg-pilot-p3）同样缺三字段——管线里 01 恒 FORCE_FIXED 不触发
  gap_retrieve，无行为差异；若未来管线要开 GAP_RETRIEVE 需同步补，登记不修。

## 执行纪律
- 第一个 tool call 读 worker.py 全文（~30 行）+ run.py 场景表（27-60 行）+ 判定分支（180-200 行）。
- 顺序：worker.py → run.py 场景 → run.py 判定 → 跑 01-F → 跑 01-A/B/C/D 回归 → 回执。
- 每步 think ≤3 行；最终回答只贴回执摘要 ≤10 行。
