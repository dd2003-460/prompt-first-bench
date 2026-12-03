# origin: ai
# P6b-fix 任务书：phenom 桥接死代码两层修复 · 2026-12-03
# 依赖：P7 收口（同文件 pipeline.py，P7 在跑期间禁止动 pipeline.py/graph045.py/run.py 的 P7 改动区）。
#       本任务可先行改 graph025.py（P7 不碰它），pipeline.py 部分等 P7 收口后做。

## 缺陷（Lead 一手核 + 探针实证，非猜测）
P6b 契约："phenom gap（搜索穷尽零命中，status=phenomenological）过 bridge 后
进 claims 带 status=phenomenological，下游不得当 missing-source 错误处理"。
实测：phenom gap 过 bridge 后变 single-source → 02.5 gate 触发 arena interrupt，
契约未兑现。两层缺陷：

**L1（bridge_02_to_025，pipeline.py:67-99）**：
`srcs = ["query: %s"%q] + srcs` 把 query 计入源计数，len(srcs)>=1 恒成立，
`elif g.get("status")=="phenomenological"` 分支（要求 len(srcs)==0）永不可达。
修复：status 判定改用真实源计数 `real = len(list(g.get("sources", [])))`：
real>=2→ok / real==1→single-source / real==0 且 status==phenomenological→phenomenological /
real==0 且非 phenom→dropped（现状保留）。evidence 文本行的 sources 展示可保留 query 行
（展示≠计数），但计数必须用 real。

**L2（graph025.py，两处）**：
(a) `_parse_claims`（56 行）：`if st not in ("ok","contradiction","single-source"): st="ok"`
会把 phenom 状态强制洗成 ok——phenom 在 LLM 交叉核验路径同样被吞。
修复：白名单加 "phenomenological"。
(b) cross-check 两个 prompt（112/120 行附近）：状态枚举只列 ok/contradiction/single-source，
LLM 看不到 phenom 选项。修复：prompt 状态枚举加 phenomenological（搜索穷尽保留的唯象因子，
非缺陷，不得判 single-source），示例行不动。
gate 层（164 行 `ss=[...status=="single-source"]`）不需要改——phenom 状态天然不触发 interrupt，
这正是契约要求的行为。

## 改动边界
- pipeline.py：bridge_02_to_025 计数逻辑（≤8 行改动）+ 新场景 PIPE-P（见下，≤15 行）
- graph025.py：_parse_claims 白名单 + 两个 prompt 枚举（≤5 行）
- 不动：graph01/02/03/045、bridge 其他函数、gate 逻辑

## 验收
1. **PIPE-P 新场景**（全链确定性，秒级，Lead 已核机制）：
   场景 env 覆盖（仿 PIPE-D 的场景条件 env 处理，pipeline run() 内）：
   - 01 阶段：FORCE_FIXED=1（固定 factors，跳过 LLM；02 用 FORCE_FIXED 时不消费 01 产物，01 输出无关紧要）
   - 02 阶段：FORCE_FIXED=1 + INJECT_PERSISTENT_PENDING=1（复用 02-E 机制：g2 query→BOGUS_QUERY，
     RETRIEVE_OFFLINE=1 锁 L0 必零命中，3 轮轨迹 FAIL zpc=0→FAIL zpc=1→PHENOM-PASS，
     产出 g1(ok 多源)/g2(phenomenological, sources=[])/g3(ok 多源)——g1/g3 与 PIPE-A 同 fixture 同状态）
   - 02.5 阶段：FORCE_FIXED=1（cross-check 走 FIXED_CLAIMS 直接解析路径，跳过 LLM；
     claims 由 _fc_from_claims 从 bridge 产物派生）
   - 03/04.5：沿用现有 FIXED_STEPS/FK
   断言（pipeline 输出 JSON 或状态文件可查）：
   - bridge 后 claims 含 g2 且 status=="phenomenological"（L1 修复的直接证据；
     修复前此断言失败=变 single-source，探针已实证）
   - 02.5 trace 无 gate:INTERRUPT single_source（phenom 不被误判单源）
   - 全链 exit 0（phenom 因子合法流到 03/04.5）
   **L2 修复的验证边界（Lead 已核，勿误解）**：02.5 的 FORCE_FIXED 路径直接解析
   FIXED_CLAIMS 字符串，**不经过 _parse_claims**，故 PIPE-P 只验证 L1+FIXED 路径。
   L2（_parse_claims 白名单+prompt 枚举）作用于生产 LLM 路径（LLM 输出 phenomenological
   状态时不被洗成 ok），无确定性场景可验——回执里如实标注"L2 已改、生产路径生效、
   无确定性验收场景（同 P6b-2 性质：概率性路径）"，不硬造场景。
2. 回归：PIPE-A + PIPE-D + PIPE-P 三场景 exit 0；p3 run.py 全场景 + p2 全量 15 场景
   （p2 全量前台 ≥600s，后台 harness 撕进程组假失败）。
   PIPE-A 行为预期不变（其 fixture 命中数决定 status，修复只改变 real==0 且 phenom 的路径）。
3. 回执 `lg-pilot-p3/receipts/p6b-fix-phenom-bridge-20261203.md`：
   两层缺陷描述 + 改动行清单 + PIPE-P 输出原文 + 回归结果。

## 执行纪律
- 改前先读 bridge_02_to_025 全文（67-99 行）+ graph025 40-70/95-140/155-180 行，行号以实际为准。
- 顺序：graph025 L2（P7 不碰，可先做）→ pipeline L1 → PIPE-P 场景 → 逐步跑验收。
- 每步 think ≤3 行；卡住（同错 ≥2 次）停，回执写卡点；最终回答只贴回执摘要 ≤15 行。
- 不要 git commit（Lead 验收后提交）。
