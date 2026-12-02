# 05-accept: 预算控制实验基础路径 — 验收对照

日期: 2026-11-29 · 任务卡: `modules/D-decomp-state-machine/T53-bus/budget-base-path/TASK.md`

## 验收对照（任务卡三阶段）

| 阶段 | 任务卡要求 | 交付物 (handle) | 验收 |
|---|---|---|---|
| 03-exec | 补评分 4 run（150-r3/300-r1/r2/r3），复用管线不重写 | `modules/B-pipeline-ablation/analyze_q9_budget_curves.py`（薄 wrapper：复用 `analyze_q9e_scan` 的 parse_runs/build_result/layer_coverage + `q9_gold_signatures.SIG` 机械判分；inst 轴 10 run 复用已落盘探针，300-r2/r3 同口径补判） | ✅ 零 LLM 调用，bge-m3 本地 CPU |
| 03-exec | analysis.json 12/12 全覆盖（n_runs_per_budget 各 3） | `modules/B-pipeline-ablation/data/q9-budget-scan/analysis.json` → `n_runs_per_budget: {50:3, 100:3, 150:3, 300:3, 719:0}` | ✅ |
| 03-exec | 三轴曲线 + B\* 落盘（脚本生成不手抄） | `modules/B-pipeline-ablation/data/q9-budget-scan/analysis-curves-20261128.json`（per_run 12 条 + curves 4 档 + bstar 三轴 + constraint_binding + monotonicity_rep_level + caveats） | ✅ |
| 03-exec | 门禁：py_compile / json 可解析 / 每改动项有 commit | `python3 -m py_compile` 通过；两 json `json.load` 通过；commit `972fd55c9` | ✅ |
| 04-verify | 三轴数字可复算（抽 2 档） | `modules/D-decomp-state-machine/T53-bus/budget-base-path/verify.md` 检查 1a/1b：档 100/300 独立重算 == 落盘 | ✅ |
| 04-verify | 判决口径齐全（stop_reason/约束绑定/剔除注记） | verify.md 检查 2a-2d：12/12 stop_reason；300 档 1/3 depth_ceiling 未触发剔除（注记已写）；重锚纪律未触发 | ✅ |
| 04-verify | 效度 caveat 6 条逐条标注 | verify.md 检查 3a-3f：6 条全标注（3b 阈值伪影 = 影响显著，降级 cov 权重；3d 719 缺失 = 限域） | ✅ |
| 04-verify | 门禁：verify.md 全项有证据 handle / 复算一致 | verify.md 15 项全有 handle；gate 44 格 + inst 12 run 交叉一致 | ✅ |
| 05-accept | 主判决（§4.1）+ 次判决（§4.2） | 设计文档 §6.1：主判决 = **不成立**（无效判据「cov 全档 < 0.10」触发，sim_medians 0.583-0.600 全 < 0.70 阈值 → 判官伪影风险，inst 轴零 LLM 呈清晰预算响应 0.032→0.222 为主信号）；次判决 = 本批无法裁决（条件性输入：inst 轴 150 未饱和，倾向 300 方向对，不构成推翻 D 冻结） | ✅ |
| 05-accept | 设计文档追加「判决执行记录」节 | `tasks/B-pipeline-ablation/stage-ablation/budget-control-experiment-design-20261128.md` §6（结论 + 三轴曲线摘要 + B\* + 效度注记含 719 缺失 + commit 链 + §4.3 诊断指向） | ✅ |
| 边界 | 不 push | 全程仅本地 commit，未执行 push | ✅ |
| 边界 | 不补跑任何 run | 12 run 全为 11-27/11-28 在盘原文件，本任务零新 run | ✅ |
| 边界 | 不碰 quarantine-20261127/ | 未读写该目录（仅在设计文档/curves 注记中引用其存在） | ✅ |
| 边界 | 不修改 12 个 run 原始文件 | `git status` q9-budget-scan 目录 clean（tracked run json 无 diff） | ✅ |

## 最终 commit 列表

| commit | 阶段 | 内容 |
|---|---|---|
| `972fd55c9` | 03-exec | 补评分 4 run → analysis.json 12/12 + analysis-curves-20261128.json + analyze_q9_budget_curves.py |
| `977593e6f` | 04-verify | verify.md 对照表（复算一致 + 口径齐全 + caveat 逐条） |
| （本 commit） | 05-accept | 设计文档 §6 判决执行记录 + accept.md + cc-state history |

## 判决一句话

**Q9 域 [50,300] 预算范围内：cov 轴因 0.70 阈值（gpu 域标定，Q9 域 sim_medians 0.583-0.600）全档压平 →
§4.1 无效判据触发，主判决「预算控制成立」本批不成立，转 §4.3 诊断（下一步 = COS_THRESHOLD 按 Q9 域重标定，
零 LLM 分钟级）；inst 轴（零 LLM 机械）呈清晰单调预算响应（0.032→0.111→0.127→0.222，rep 级 3/3 段一致），
「预算买细节深度」机制形状成立，但 n=3 + 719 缺失限域，150 vs 300 次判决本批无法裁决。**
