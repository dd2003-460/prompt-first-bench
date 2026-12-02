# accept — budget-q9-recalib（05-accept，2026-11-29）

任务卡：`modules/D-decomp-state-machine/T53-bus/budget-q9-recalib/TASK.md`。三阶段全过 gate（cc-state.json current_index=3/3）。

## 1. 逐阶段验收对照

| 阶段 | 任务卡要求 | 落盘证据 | 通过否 |
|---|---|---|---|
| 03-exec 步骤 1/2 | 补全 4 档 sweep（50/100/150/300 × 6 阈值），先核对 50/100 一致再补 150/300 | `research/q9_threshold_recalibrate_complete.py`（门禁 assert 6 阈值 × 3 节 × 2 档逐值一致）+ `data/q9-budget-scan/threshold-recalibration-20261127.json`（budgets_done=[50,100,150,300]）@ `fecc49f02` | ✓ |
| 03-exec 步骤 3 | 阈值选择/降级判定，引 prereg 依据，不硬选 | 同上文件 `selection` 节：outcome=`cov_axis_invalid_q9`，selected_threshold=None，basis=6 阈值逐阈值机械检查，prereg_refs 引 §4.1/§4.3/§4.4 caveat 2/任务卡分支 2 @ `fecc49f02` | ✓ |
| 03-exec 步骤 4 | 重判 §4.1 三条件，落盘 | `research/q9_recalib_rejudge.py` + `data/q9-budget-scan/recalib-rejudge-20261129.json`（条件 1 部分通过单轴 / 条件 2 B*=50 落区间外 / 条件 3 不可评；主判决仍不成立）@ `16d0de806` | ✓ |
| 04-verify | sweep 可复算 + 判定对照 prereg + 三条件对照 §4.1，落盘对照表 | `verify.md`（5 节对照表：sweep 抽档独立重算 + 三轴/inst/confirmed 全 12 run 独立重算 12/12 + seg 4 格 + B* 斜率；无事后合理化；caveat 3 条）@ `c58d98fe0` | ✓ |
| 05-accept | 设计文档追加 §6.x 节 + accept.md + commit | 设计文档 `§6.6 重标定与重判记录`（重标定结果 + 重判三条件 + 最终结论一句话）+ 本文件 @ 本 commit | ✓ |

## 2. 最终结论（一句话，已写入设计文档 §6.6）

预算机制在 Q9 域 [50,300] 内——**cov 轴无效**（bge-m3 cosine 正负分布重叠，仪器问题非机制否定，降级旁证）、
**inst 轴有效**（零 LLM 机械，0.0317→0.1111→0.1270→0.2222，rep 级 3/3 段单调，300 档仍有边际增益）、
**gate 轴弱信号**（0.70 下近平，不具独立判决力）；对「预算买细节深度」机制形状的净判决 =
**部分成立**（细节深度轴由 inst 单独支撑成立），「预算控制整体覆盖」在本批不可判（待换仪器新实验，§4.3 纪律）。

## 3. 最终 commit 列表（本会话，全部本地未 push）

| commit | 内容 |
|---|---|
| `fecc49f02` | 03-exec：sweep 4 档补全 + selection 降级判定（脚本 + recalibration 文件） |
| `16d0de806` | 03-exec：§4.1 三条件重判（脚本 + recalib-rejudge 文件） |
| `c58d98fe0` | 04-verify：verify.md 对照表 |
| （本 commit） | 05-accept：设计文档 §6.6 + accept.md + cc-state.json 3/3 |

## 4. 边界遵守（全程）

- 不 push：全部本地 commit ✓
- 不重跑 run：只本地 CPU encode + 正则判分，12 run 原始文件未动 ✓
- 不碰 quarantine：`quarantine-20261127/` 未读写 ✓
- 零 8787 调用 ✓

## 5. 未决/后续（不阻塞本单）

1. cov 轴换仪器（非 bge-m3 cosine，或 Q9 域重标定 embedding 模型）→ 新实验（§4.3 纪律）。
2. 719 档补测（本批 4 档判决，上界档缺失 = §6.3 caveat 4）→ 新实验。
3. 条件 3 旁证形态（trunk 全 0 / detail 非零，与假说相反）待 cov 恢复后另判。
