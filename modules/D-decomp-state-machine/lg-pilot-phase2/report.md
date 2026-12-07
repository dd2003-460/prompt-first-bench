# origin: ai
# lg-pilot-phase2 单元 · report（补写 2026-12-08，抽自 result-run-output-phase2.txt 头部轨迹）

## 结论
1. **A 场景 PASS**（正常跑通）：3 缺口全 filled、verify covered 全集、gate:PASS，trace_len=6、reworks=0。
   → `result-run-output-phase2.txt`（conf 0.9，一手轨迹）
2. **B 场景 PASS**（崩溃续跑）：killed=True、ck_at_restart=3、dup=[]（节点无重复）、gate:PASS。
   → 同文件（conf 0.9）
3. **C 场景 PASS**（gate FAIL 回环）：plans=3、gate_FAILs=1、gi_filled=True、reworks=1 后收敛。
   → 同文件（conf 0.85）
4. **真实检索有效**：search 命中真实文件（01-goal-decomposition.md / INDEX.md / 00-common-review.md 等），
   非占位。→ 同文件 TRACE 行（conf 0.9）

## 数据
本单元原位：`graph.py`（带环图）、`run.py`、`result-A/B/C.json`、
`result-run-output-phase2.txt`（轨迹）、`research-notes/`（真实笔记语料：budget-*.md）、`ckpt*.sqlite`。

## 素材缺口
- D 场景（result-D.json 存在但其轨迹段未在 result-run-output-phase2.txt 头部 8 行内见到），
  D 场景的判定结果未读全文，标 [待核验]。
- external/interrupt 分支的触发证据：A/B/C 轨迹未见 external 缺口触发 interrupt 的记录，
  该分支是否实测过无落盘证据，未编。
