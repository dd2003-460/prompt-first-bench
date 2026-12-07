# origin: ai
# lg-pilot-p3 单元 · report（补写 2026-12-08，抽自 receipts/ 各回执头部）

## 结论
1. **跨进程 resume bug 确诊并修复**（P5b）：死因=pipeline 用 MemorySaver（进程退出即丢）而
   run/worker 用 SqliteSaver → call2 新进程无 02.5 断点 → gate 再 interrupt → 04.5 悬空 END-CAP。
   修法：MemorySaver→SqliteSaver（ckpt-pipeline.sqlite）+ RESUME_FIX_SINGLE_SOURCE env
   + 修 `ps["stage_index"]` 循环内递增导致的恒真比较 bug。PIPE-A PASS、PIPE-D 双进程 PASS、
   回归 16 场景全符合预期。→ `receipts/p5b-pipeline-20261203.md`（conf 0.85，死因一手确诊）
2. **回退信号源落地**（P7a）：graph045 gate 加 `repair_stage` 字段 + missing_verification 判定
   （refs 空→`gate:REPAIR`→repair_stage="03"）；注入仅在 reworks==0 时触发防环转重触发。
   → `receipts/p7-rollback-edge-20261203.md`（conf 0.85）
3. **pipeline while 化 + 回退捕获**（P7b）：for→while、MAX_ROLLBACKS=2 硬顶、rollbacks 随 ps 落盘
   （跨进程 resume 安全）、注入一次性双保险（env 置位且 rollbacks==0 + 回退瞬间 pop env）。
   → `receipts/p7b-rollback-pipeline-20261203.md`（conf 0.8；⚠️ 回执明示未 git commit）

## 数据
本单元原位：`graph025.py`/`graph045.py`/`pipeline.py`/`run.py`/`worker.py`、
`receipts/`（p5a 状态视图、p5b、p6b×2、p7、p7b + _pipe-*.json 轨迹）、`result-*.json`、`ckpt*.sqlite`。

## 素材缺口
- P7b 的 PIPE-E 场景最终 PASS/FAIL 判定行未在回执头部见到（回执只到改动清单），
  场景结果需读回执全文或 receipts/_pipe-d-*.json 确认——本补写未读全文，标 [待核验]。
- missing_source 回退（02 来源谱系）：P7 回执明示"本期不实现"，无数据。
