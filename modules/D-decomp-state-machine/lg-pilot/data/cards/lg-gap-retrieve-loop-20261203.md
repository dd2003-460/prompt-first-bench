# lg 状态机：缺口触发外部检索闭环 — 落地方案

日期 2026-12-03 ｜ 对象 `modules/D-decomp-state-machine/lg-pilot-p2/graph01.py`（01 分解图）
状态：方案待确认，未动代码

## 0. 结论先行

rework 的核心环（`decompose→ortho-check→challenge→gate` 回环 + 定向 rework）**已实现且能跑通**
（01-C 场景今天 PASS）。坏的是**缺口→检索→再分解这条支线没接线**，三处断点：

| # | 断点 | 硬证据 |
|---|------|--------|
| 1 | local/external 缺口被检出后直接丢弃，不触发检索也不触发 rework | `graph01.py:444-448` `gate()` 只对 `kind=="basis"` 的缺口 `interrupt`，其余只写产物 |
| 2 | 01 图拿不到 evidence，decompose 的检索合并分支永不生效 | `worker.py:26` 给 graph01 的输入无 `evidence` 字段；`graph01.py:155` `state.get("evidence","(无)")` 恒为 `(无)` |
| 3 | retrieve.py 是死代码，无人调用 | `run.py`/`worker.py`/`pipeline.py` 全仓 grep 无 `retrieve` 引用 |

目标闭环：**检出 local/external 缺口 → 检索补料 → 只针对缺口概念做针对性再分解 → 回归校验锁定项没被偷改**。

## 1. 缺口分类与处置路由（核心设计）

`_parse_factors`（`graph01.py:70-77`）已把缺口分成三类，处置各不相同：

| kind | 判定词 | 处置 | 通道 |
|------|--------|------|------|
| `local` | 默认 | 本地检索补料，**图内闭环** | 新增 `gap-retrieve` 节点（确定性，复用 `retrieve.py`） |
| `external` | 文献/论文/arxiv/外部 | 外查补料，**图外 interrupt**（复用 02.5 范式） | `gate` 里 `interrupt` + `Command(resume=...)` |
| `basis` | 换基/新框架/理论框架 | 不可逆决策，停下等人工 | 现状保留（`graph01.py:448`） |

关键原则（沿用现有定向 rework 的锁定机制 `graph01.py:183-221`）：
**检索只针对缺口 concept 补料，已通过的因素锁定不动**，避免"每次 rework 全量重写"导致振荡。

## 2. 改哪几个文件

### 2.1 `graph01.py` — 主战场

**(a) 状态字段**（`class S`，`graph01.py:16-29`）新增：
```python
gap_evidence: str        # 本轮针对缺口检索到的片段，喂 decompose
retrieved_gaps: List[str]  # 已检索过的缺口 id（防重复检索死循环）
```

**(b) 新增节点 `gap_retrieve(state)`**（确定性，无 LLM）：
- 读 `state["gaps"]`，挑 `kind in (local, external)` 且 id 不在 `retrieved_gaps` 的缺口
- local → 调 `retrieve.search_for_queries([缺口描述])`（见 2.3）拿本地片段
- external → 标记待外查（图内不阻塞，交给 gate interrupt）
- 把片段拼进 `gap_evidence`，把已检索 id 累加进 `retrieved_gaps`
- 若无新缺口可检索 → 原样返回（让 gate 正常判定）

**(c) 改 `gate()`**（`graph01.py:441-457`）：
现状只有 basis 缺口 interrupt。改为：
```
basis 缺口      → interrupt（不变）
external 缺口   → interrupt("arena 外查: <缺口id>"), resume 后把外查结果写进 gap_evidence
local 缺口且未检索过 → 路由到 gap_retrieve（新增边），检索后回 decompose
```

**(d) 改 `route_after_gate()`**（`graph01.py:459-461`）：
现在只判 `gate:FAIL→decompose`。增加 `gate:RETRIEVE→gap_retrieve` 分支。

**(e) 改 `decompose()`**（`graph01.py:138-257`）：
现有 `ev = state.get("evidence","(无)")`（`graph01.py:155`）改为合并 `gap_evidence`：
```python
ev = state.get("gap_evidence", "") or state.get("evidence", "(无)")
```
这样已有的"把检索片段并入因子树"prompt 分支（`graph01.py:156`）自然生效，**不用新增 prompt 分支**。
针对性再分解复用现有定向 rework 路径（`graph01.py:183-221`）：把缺口关联因素设为 `rewrite_ids`，其余锁定。

**(f) 图拓扑**（`build_graph`，`graph01.py:463-474`）：
```
decompose → ortho-check → challenge → gate
   ↑                                    │
   │          ┌─────────────────────────┤
   └──gate:FAIL┘                  gate:RETRIEVE
                                      ↓
                                  gap_retrieve → decompose
```
新增 1 个节点 + 2 条边，不破坏现有 4 节点环。

### 2.2 `worker.py` — 接线

`worker.py:26` graph01 输入补 `evidence` 与 `gap_evidence` 字段：
```python
inp = None if n>0 else {"goal":GOAL, "evidence":os.environ.get("EVIDENCE","(无)"),
                        "gap_evidence":"", "retrieved_gaps":[], "trace":[],
                        "reworks":0, "factors":[], "gaps":[]}
```
（resume 路径 `n>0` 时 inp=None，字段从 checkpoint 恢复，不受影响。）

### 2.3 `retrieve.py` — 从死代码激活 + 去硬编码

现状 `KEYWORDS` 写死投机解码等 14 个词（`retrieve.py:11-13`），对通用目标是死板的。改造：
- 抽出 `search_for_queries(queries, k=8, cpc=400)` 公共函数（现 `search()` 逻辑复用）
- 关键词来源改为**从 goal + 缺口描述动态抽取**（取名词短语/英文术语），不再硬编码
- 保留 `EXCLUDE` 防作弊名单（`retrieve.py:9`，排除 gold/venv 防泄漏）
- `main()` 保留，向后兼容独立脚本调用

### 2.4 `run.py` — 加测试场景

新增场景（照现有 A/B/C/D/E 模式）：
- `01-F`：注入 local 缺口（`INJECT_LOCAL_GAP=1`），断言 trace 出现 `gap-retrieve` 且检索片段并入因子树
- `01-G`：注入 external 缺口，断言 `__interrupt__` 含外查提示；`--resume` 后断言缺口补料、`gate:PASS`

## 3. 停止机制（防死循环，沿用现有三层）

缺口检索必须有自己的护栏，否则会"检索→再分解→又报缺口→再检索"无限循环：
- 复用 `MAX_REWORKS=6`（`graph01.py:13`）
- `retrieved_gaps` 去重：同一缺口 id 只检索一次，检索过仍报 → 计入 `zero_progress_count`
- 复用 `ZERO_PROGRESS_LIMIT=2`（连续 2 轮 delta=0 停）
- external 缺口 interrupt 后 resume 只补一次，仍 external → 降级为 local 处理或 END-STOP

## 4. 风险与注意点

1. **`decompose()` 已 120 行**，本次只改 evidence 取值 + 复用定向 rework，不新增分支，可控。但若后续要把"缺口关联因素→rewrite_ids"做细，建议先把 decompose 三条 prompt 分支抽成独立函数。
2. **retrieve 动态抽词质量决定闭环效果**——这是方案里最不确定的一环。建议先做 local 闭环（确定性、可测），external 外查走 02.5 现成范式，分开验证。
3. **02.5 的 interrupt/resume 有已知坑**（`pipeline.py:13-14` 注释：`Command(resume=None)` 触发 pregel UnboundLocalError，必须传非 None 值）。01 图复用同一范式时照抄"传非 None resume 值"。
4. **不碰 `ralph_runtime`**——那是独立系统，与本方案无关（上一轮误诊已纠正）。

## 5. 验证清单（改完必跑）

- [ ] `python3 run.py 01-F` PASS：local 缺口触发 gap-retrieve，片段并入因子树
- [ ] `python3 run.py 01-G` PASS：external 缺口 interrupt → resume 补料 → gate:PASS
- [ ] 回归：`01-A/B/C/D/E` 全 PASS（现有场景不被破坏）
- [ ] 死循环护栏：构造"检索后仍报同缺口"用例，断言 ≤2 轮后 END-STOP
- [ ] `retrieve.py` 独立调用仍工作（向后兼容）

## 6. 下一步

确认后按 2.1→2.2→2.3→2.4 顺序实现，先 local 闭环（01-F）跑通再接 external（01-G）。
每步给 diff + 跑通结果。
