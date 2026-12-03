# origin: ai
# P9a 回执：gap_retrieve 闭环接线 + 01-F 场景（幽灵功能激活）· 2026-12-03

## 结论（一行）
**gap_retrieve 闭环已激活**：01-F PASS（trace 含 `gap_retrieve:did=['gl']` 且 hits 非零、evidence 含检索片段、末行 gate:PASS、1 轮收敛），01-A/B/C/D 回归全 PASS。

## 改动 diff（共 2 处，graph01.py 未动）

### 1. worker.py:26（graph01 分支 inp 补三字段）
```diff
-        inp = None if n > 0 else {"goal": GOAL, "trace": [], "reworks": 0, "factors": [], "gaps": []}
+        inp = None if n > 0 else {"goal": GOAL, "evidence": os.environ.get("EVIDENCE", ""), "retrieved_gaps": [], "ext_zero_gaps": [], "trace": [], "reworks": 0, "factors": [], "gaps": []}
```
evidence 从 EVIDENCE env 取（默认空串）；retrieved_gaps/ext_zero_gaps 空列表。else 分支未改。

### 2. run.py（加 01-F 场景 + 硬判定分支）
场景表（置于 03-D 之后、01-E 注释之前）：
```python
# P9a: 01-F gap_retrieve 闭环激活 (INJECT_LOCAL_GAP+GAP_RETRIEVE+offline, 全确定性)
"01-F": dict(mod="graph01", goal=GOAL01, env={"FORCE_FIXED":"1","FIXED_FACTORS":FF,"INJECT_LOCAL_GAP":"1","GAP_RETRIEVE":"1","RETRIEVE_OFFLINE":"1","ARTIFACT_SLUG":"f-gapretrieve"},
             art="output/01-decomposition-f-gapretrieve.md", ids=["f1","f2","f3","f4"]),
```
判定分支（置于通用 `-E` 软判定前，照 01-E 硬判定模式）：
```python
elif tag == "01-F":
    # 硬判定: 闭环跑通(gl 检索命中非零) + evidence 含检索片段(比初始 EVIDENCE 追加)
    #        + 收敛 gate:PASS + ≤2 轮 reworks (注入 gap 检索后不产新 gap, 应 1 轮收敛)
    p = spawn(sc, thread)
    done = wait_done(p, 300)
    if p.poll() is None: p.kill(); p.wait()
    st = load(); tr = (st or {}).get("trace", [])
    did_line = next((t for t in tr if t.startswith("gap_retrieve:did=")), "")
    did_ok = ("'gl'" in did_line) and ("'gl': 0" not in did_line)
    ev = (st or {}).get("evidence", "")
    ev_ok = len(ev) > len(EVIDENCE)  # 初始 evidence=EVIDENCE(run.py:82 传入), 追加检索片段才变长
    reworks = (st or {}).get("reworks", 0)
    ok = (done and st is not None and did_ok and ev_ok
          and tr and tr[-1] == "gate:PASS" and reworks <= 2)
    res["pass"] = ok
    res.update(did_line=did_line, evidence_len=len(ev), reworks=reworks, trace=tr)
```
判定口径说明：run.py:82 spawn 无条件注入 EVIDENCE env，故 01-F 初始 evidence=EVIDENCE 文本（非空）；
"evidence 含检索片段" 判为 `len(evidence) > len(EVIDENCE)`（检索片段追加后变长），比单纯判非空更严。

## 01-F trace 原文
```
decompose:fixed reworks=0 | decompose:injected-local-gap | ortho-check:n=4 gaps=1 fail=[] |
challenge:rewrite=[] locked=['f1', 'f2', 'f3', 'f4'] | gate:RETRIEVE gaps=['gl'] reworks=0 |
gap_retrieve:did=['gl'] hits={'gl': 1} | decompose:fixed reworks=1 |
ortho-check:n=4 gaps=0 fail=[] | challenge:rewrite=[] locked=['f1', 'f2', 'f3', 'f4'] | gate:PASS
```
- `gap_retrieve:did=['gl'] hits={'gl': 1}`：gl 检索命中 1 条（L0 offline，fixtures/roofline-notes.md，query "roofline knee" 命中）
- evidence 末尾追加检索片段（evidence_len=339，初始 EVIDENCE 仅 64 字符）：
  `## [L0:local:roofline-notes.md] (local) # Roofline notes Arithmetic intensity (AI) = FLOPs / bytes moved. Roofline knee: AI_knee = peak_FLOPS / bandwidth. ...`
- reworks=1（1 轮收敛，≤2 达标；去重保证 gl 只检索一次，第二轮 gaps=0 不再 RETRIEVE）
- 末行 gate:PASS（闭环收敛，无无限 RETRIEVE）

## 回归结果表
| 场景 | PASS | 备注 |
|------|------|------|
| 01-F | ✅ True | 本任务新增，闭环激活 |
| 01-A | ✅ True | 正常路径，GAP_RETRIEVE 关=逐字节不变 |
| 01-B | ✅ True | 崩溃续跑 |
| 01-C | ✅ True | 环转（gate:FAIL→rework→PASS，reworks=1） |
| 01-D | ✅ True | 中断（basis gap interrupt） |
| 01-E | 未跑 | 真 LLM ~105s，任务书标可选 |

回归命令：`for t in 01-A 01-B 01-C 01-D; do python3 run.py $t; done`（run.py main() 只取 argv[1]，多 tag 不支持，属既有行为，未扩）。

## 已知边界（注明，不硬修）
- LLM 路径产的 gap 无 query 字段（_parse_factors 只产 id/text/kind），gap_retrieve 用
  `g.get("query") or g.get("text","")` 兜底=text 检索——生产路径检索质量取决于 text 质量，
  属设计现状非本任务范围。
- pipeline.py 01 阶段 inp（lg-pilot-p3）同样缺三字段——管线里 01 恒 FORCE_FIXED 不触发
  gap_retrieve，无行为差异；若未来管线要开 GAP_RETRIEVE 需同步补，登记不修。

## 未做
- 未 git commit（Lead 验收后提交）。
- graph01.py 未动（闭环代码完整，Lead 已核）。
- 01-E 未跑（可选，真 LLM ~105s）。
