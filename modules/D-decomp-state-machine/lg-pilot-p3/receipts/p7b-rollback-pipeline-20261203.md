# P7b 回执 — pipeline while 化 + 回退捕获 + PIPE-E 场景 · 2026-12-03

## 范围
pipeline.py（for→while 回退边）+ run.py（PIPE-E 场景转发）。graph045.py 不动（P7a 已收口）。

## 改动清单
### pipeline.py（净增 ~52 行）
1. `MAX_ROLLBACKS = 2` 常量（回退硬顶，防无限回退）。
2. `load_state()`：`ps.setdefault("rollbacks", 0)` —— 回退计数随 ps 落盘，跨进程 resume 安全。
3. `run()`：`for i in range(...)` → `while i < len(STAGES)`；末尾 `i += 1`。
4. 注入（一次性双保险）：
   - PIPE-E 场景在 env 设 `INJECT_MISSING_VERIFICATION=1`；
   - 04.5 inp 构造：`unverified = ["s2"]` 当且仅当 env=1 **且** `ps["rollbacks"]==0`（回退重跑 04.5 时不重注入）；
   - 回退瞬间 `os.environ.pop("INJECT_MISSING_VERIFICATION")`（第二道一次性闸）。
5. 04.5 inp 显式复位（v2 硬约束，防 carry over）：`repair_stage=None`、`unverified_refs=[]`（注入时填）、`sources_map` 从 claims025 构造（phenom 剔除）。
6. 回退捕获（gate:PASS 检查前拦截）：`rs = vals.get("repair_stage")` 且在 STAGES 内 →
   - `rb < MAX_ROLLBACKS`：计数+1 落盘、`sw().event("gate_fail_rework", "rollback 04.5 -> 03 (n/2)")`、`i = tgt; continue`；
   - 超限：打印 `PIPE-ROLLBACK-CAP`，return 1。
7. 回退重跑保留前次 trace（`_prev_tr` 拼接，回退转换在输出 trace 中可见）。
8. 输出加 `out["rollbacks"]`（断言用）；`main()` 场景表加 PIPE-E。

### run.py（净增 9 行）
`PIPE_SCEN = {"PIPE-A": {}, "PIPE-D": {}, "PIPE-E": {"INJECT_MISSING_VERIFICATION": "1"}}`；
main 入口识别 PIPE-* 转发 pipeline.py（env 叠加注入），其余场景路径不变。

## 验收（Lead 独立复跑，2026-12-03 20:45，clean 状态文件后）
| 场景 | exit | 关键断言 | 结果 |
|------|------|---------|------|
| PIPE-E | 0 | rollbacks=1；04.5.trace 含 `gate:REPAIR missing_verification=['s2'] -> 03` + 二次 `gate:PASS`；全 stage 末行 gate:PASS | ✅ |
| PIPE-A | 0 | rollbacks=0；04.5.trace 无 REPAIR；全 PASS | ✅ |
| PIPE-D | 0 | 停在 02（arena interrupt 基线行为） | ✅ |
| p3 全场景 | 0 | `{'025-A':T,'025-B':F,'025-C':T,'025-D':T,'045-A':T,'045-B':F,'045-C':T,'045-D':T}` = HEAD 基线（025-B/045-B 已知 False 基线） | ✅ |
| p2 全场景 | 0 | 16 场景全 PASS（01-A..03-E） | ✅ |

PIPE-E 回退 trace 实录：
```
04.5: final-review:fixed reworks=0 | regime-check:n=3 fail=[] | gate:REPAIR missing_verification=['s2'] -> 03
     | final-review:fixed reworks=0 | regime-check:n=3 fail=[] | gate:PASS
03:   step-gen:fixed reworks=0 | dep-check:n=4 fail=[] | gate:PASS  (重跑)
```

## 卡点/备注
- **双 sub 并发写事故（Lead 记录）**：旧整包 P7 sub（deleg_03039567，20:14 派发）未死，20:24-20:39 与新 P7b（deleg_17430f55）并发 patch pipeline.py。Lead 20:42 发现后停新 sub、冻结磁盘、独立复跑验证——两 sub 实现收敛一致（均按 v2 任务书），混合态经 Lead 全量回归确认可用。教训：派发前必须确认旧 sub 真死（ps + transcript 末时间戳），不能信滞后的 interrupted 状态。
- `gate_fail_rework` event kind 已被 lg_status 接受（PIPE-E 实跑无 ValueError）。
- 生产触发路径（missing_source 真实谱系）仍未接线——结构性缺口登记 G14（04.5 输入无 02 来源谱系，需跨阶段 lineage 映射，超出 P7b 边界）。PIPE-E 注入是当前唯一触发路径。

## 结论
P7b 收口。P7（P7a+P7b）全链完成：04.5 证据链断 → 条件边回退 03 → 重跑 → PASS，护栏 MAX_ROLLBACKS=2，计数落盘。
