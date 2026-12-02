# T53-bus budget-base-path — 阶段 05 验收（stage-gate: budget-base-path）

> origin: ai · 2026-11-29 · 执行通道：CC 总线（modules/D-decomp-state-machine/T53-bus/budget-base-path/），非标准 loop 通道
> 工件映射：本 goal 的 01/03 等价工件 = 任务卡 `modules/D-decomp-state-machine/T53-bus/budget-base-path/TASK.md`（唯一指令来源，含 3 阶段分解），
> 04 等价工件 = `modules/D-decomp-state-machine/T53-bus/budget-base-path/verify.md`，05 = 本文件 + `modules/D-decomp-state-machine/T53-bus/budget-base-path/accept.md`。
> loop-artifacts/stages/01..04.5 无本 goal 条目属通道差异非缺失（先例：T53b-05-accept.md 同判）。

## 验收标准逐项检查（TASK.md 三阶段门禁，不许抽样）

| # | 标准 | 判定 | 证据 |
|---|---|---|---|
| 1 | 补评分 4 run（150-r3/300-r1/r2/r3），复用管线不重写 | 达标 | `modules/B-pipeline-ablation/analyze_q9_budget_curves.py`（薄 wrapper：复用 analyze_q9e_scan 的 parse_runs/build_result/layer_coverage + q9_gold_signatures.SIG 机械判分；inst 10 run 复用已落盘探针，300-r2/r3 同口径补判）；零 LLM 调用（bge-m3 本地 CPU） |
| 2 | analysis.json 12/12 全覆盖 | 达标 | `modules/B-pipeline-ablation/data/q9-budget-scan/analysis.json` → `n_runs_per_budget: {50:3, 100:3, 150:3, 300:3, 719:0}` |
| 3 | 三轴曲线 + B\* 落盘（脚本生成不手抄） | 达标 | `modules/B-pipeline-ablation/data/q9-budget-scan/analysis-curves-20261128.json`（per_run 12 条 + curves 4 档 + bstar 三轴 + constraint_binding + monotonicity_rep_level + caveats 5 条） |
| 4 | 门禁：py_compile / json 可解析 / 每改动项有 commit | 达标 | `python3 -m py_compile` 通过；两 json `json.load` 通过；commit `972fd55c9` |
| 5 | 三轴数字可复算（抽 2 档） | 达标 | verify.md 检查 1a/1b：档 100（cov_leaf 0.0317 / cov_gate 0.0606 / inst 0.1111）与档 300（0.0476 / 0.0606 / 0.2222）独立重算 == 落盘；inst 12 run 独立 SIG 重算全一致；gate 44 格交叉一致 |
| 6 | 判决口径齐全（stop_reason/约束绑定/剔除注记） | 达标 | verify.md 检查 2a-2d：12/12 stop_reason（budget_cap×11 + depth_ceiling×1）；300 档 1/3 非 budget_cap < 2/3 未触发 §3.4 剔除（注记已写）；重锚纪律全档未触发（max dev 0.0067） |
| 7 | 效度 caveat 6 条逐条标注 | 达标 | verify.md 检查 3a-3f：6 条全标注（3b 阈值伪影=影响显著降级 cov 权重；3d 719 缺失=限域 [50,300]） |
| 8 | 主判决（§4.1）+ 次判决（§4.2）落盘 | 达标 | 设计文档 §6.1：主判决=不成立（无效判据「cov 全档<0.10」触发，sim_medians 0.583-0.600 全<0.70 阈值）；次判决=本批无法裁决（条件性输入：inst 轴 150 未饱和倾向 300 方向对，不构成推翻 D 冻结） |
| 9 | 设计文档追加「判决执行记录」节 | 达标 | `tasks/B-pipeline-ablation/stage-ablation/budget-control-experiment-design-20261128.md` §6（结论+曲线摘要+B\*+效度注记含 719 缺失+commit 链+§4.3 诊断指向） |
| 10 | 边界：不 push / 不补跑 / 不碰 quarantine / 12 run 原始文件零修改 | 达标 | 全程仅本地 commit；12 run 全为 11-27/11-28 在盘原文件；quarantine-20261127/ 未读写；`git status` q9-budget-scan 目录 clean |

## commit 链

| commit | 阶段 | 内容 |
|---|---|---|
| `972fd55c9` | 03-exec | 补评分 4 run → analysis.json 12/12 + analysis-curves-20261128.json + analyze_q9_budget_curves.py |
| `977593e6f` | 04-verify | verify.md 对照表（复算一致 + 口径齐全 + caveat 逐条） |
| `1581083bb` | 05-accept | 设计文档 §6 判决执行记录 + accept.md + cc-state history |
| `03eada042` | 05-accept | §6.5 commit 链自引用回填 |

## pfb 额外检查（sop/pfb-domain/scoring.md「实验发现 → 生产路径」）

问：这次验证出的东西，有没有哪条该写进 `loop/prompt-first/` 或 harness 引导式臂？

**答：无 prompt 改动（不落地）。** 理由（对照判断标准逐条）：
1. 本批核心发现 = **评分仪器侧**：COS_THRESHOLD=0.70（gpu 域标定值）在 Q9 域全档压平（sim_medians 0.583-0.600 < 0.70）→
   cov 轴失效，主判决转 §4.3 诊断（阈值按 Q9 域重标定）。这是 scorer 侧改进，非 prompt 机制结论 → 命中「❌ 不落地：纯 scorer 侧改进」。
2. inst 轴（零 LLM 机械判分）呈清晰预算响应 = **测量/理论结果**，非异族 judge 验证的 prompt 机制结论（先例：2026-11-24 idea53 同判「不落地：非异族 judge 验证的机制结论、非一句话级 prompt 改动」）。
3. 生产连接 = 诊断分支（COS_THRESHOLD 重标定 → 重判 §4.1 三条件）属新实验步骤，按设计文档 §4.3「任何分支触发 = 新实验（新 prereg）」另立任务卡，不在本 goal 内落地。

## 结论

10/10 验收项达标 → goal complete。判决一句话：Q9 域 [50,300] 内 cov 轴因阈值伪影全档压平 → §4.1 无效判据触发，
主判决「预算控制成立」本批不成立，转 §4.3 诊断（下一步 = COS_THRESHOLD 按 Q9 域重标定，零 LLM 分钟级）；
inst 轴（零 LLM）「预算买细节深度」机制形状成立（0.032→0.222，rep 级 3/3 段一致）。

## 下一 goal

不静默 create（goal-template §3：新 goal 只从讨论结论或用户明确下达的任务发现）。
已识别的可执行待办（诊断分支：COS_THRESHOLD 按 Q9 域 sim 分布重标定 + 重判 §4.1 三条件，零 LLM 分钟级）
已写入设计文档 §6.4 作为预注册下一步，等 Lead/D 确认后另立任务卡（新 prereg 检查点，设计文档 §5.3 第 6 条）。
