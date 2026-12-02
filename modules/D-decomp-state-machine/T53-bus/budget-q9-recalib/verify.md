# verify — budget-q9-recalib（04-verify，2026-11-29）

任务卡：`modules/D-decomp-state-machine/T53-bus/budget-q9-recalib/TASK.md` 阶段 2。对照表：检查项 | 证据 | 通过否。
复算环境：`/usr/bin/python3`（sentence_transformers 5.1.2，bge-m3 本地 CPU），零 8787 调用，未重跑任何 run，未碰 quarantine，未改 12 个 run 原始文件。

## 1. sweep 数字可复算

| 检查项 | 证据 | 通过否 |
|---|---|---|
| 50/100 原值核对（补全脚本门禁） | `q9_threshold_recalibrate_complete.py` 运行输出 `[check] 50/100 两档 sweep/matrix/gate_sweep 复算与原盘值全一致 ✓`（6 阈值 × 3 节 × 2 档逐值 assert）；commit `fecc49f02` | ✓ |
| 150 档 sweep 独立重算 | 独立脚本（不复用生成脚本函数，直接 numpy encode）：`threshold_sweep[0.65][150]=0.144` 独立=0.144 一致；`gate_sweep[0.60][150]=0.788` 独立=0.788 一致 | ✓ |
| 300 档 sweep 独立重算 | 同上：`threshold_sweep[0.62][300]=0.369` 独立=0.369 一致；`gate_sweep[0.55][300]=1.0` 独立=1.0 一致 | ✓ |
| cov_leaf/trunk/detail 0.70 全 12 run 独立重算 | `analysis-curves-20261128.json` per_run 三值逐 run 比对：12/12 一致（layer_coverage 同口径 top1 匹配 + leaf=21/trunk=16/detail=21 分母） | ✓ |
| cov_gate 0.70 全 12 run 独立重算 | 同上：12/12 一致（11 gate unit 子集） | ✓ |
| inst 轴全 12 run 独立重算 | 同 `q9_gold_signatures.SIG` 正则签名机械判分独立重跑：12/12 一致（0.0→0.0476/0.1429…0.2381） | ✓ |
| confirmed unit 集合全 12 run 独立重算 | 独立重算 confirmed set 与盘上 `confirmed_units` 逐 run 比对：12/12 一致（如 300-r2={N-1.1.1.1, N-2.2.2}） | ✓ |
| seg_rep_agree 抽 4 格独立重算 | 0.65 50<100=7、0.65 150<300=3、0.60 100<150=3、0.55 50<100=4，独立重算全一致（rep 级命中集口径） | ✓ |
| B\* 段斜率复算 | 从 per_run 独立重算档均值+段斜率：cov_leaf (0.000634, 0.0, 0.000106)、inst (0.001588, 0.000318, 0.000635)、gate (0.001212, 0.0, 0.0) 与 `analysis-curves` bstar 节一致 | ✓ |
| 重判文件 JSON 可解析 + py_compile | `recalib-rejudge-20261129.json` json.load OK；`q9_recalib_rejudge.py` / `q9_threshold_recalibrate_complete.py` py_compile OK（precommit hook 亦过） | ✓ |

## 2. 阈值选择/降级判定对照 prereg（无事后合理化）

| 检查项 | 证据 | 通过否 |
|---|---|---|
| 判定分支走的是 prereg 预注册路径 | 任务卡 = 设计文档 §6.4 预注册下一步（「COS_THRESHOLD 按 Q9 域 sim 分布重标定 → 重判 §4.1」，commit `1581083bb` 落盘）；本任务执行该分支本身，非绕过（§4.3「任何分支触发 = 新实验」纪律遵守：未改 run、未改题面、未改 gold） | ✓ |
| 阈值网格无事后扩展 | 沿用 recalibration 文件原网格 0.50/0.55/0.60/0.62/0.65/0.70（`q9_threshold_recalibrate.py` THRESHOLDS，11-27 冻结），未新增档位 | ✓ |
| 「无候选阈值」判定逐阈值可核 | `threshold-recalibration-20261127.json` selection.basis 逐阈值机械值：0.50 饱和（全档 ≥0.901）；0.55/0.60/0.62/0.65 有区分度但 rep 级方向不可判（各阈值 ≥7/9 段数 = 1/2/2/2 < 3，且 cov 档级非单调：0.55 50>100、0.60/0.62 100>150）；0.70 全档 <0.10（0/0.018/0.018/0.027） | ✓ |
| 方向可判口径有 prereg 依据 | §4.1 条件 1 原文：「每段 3×3=9 个 rep 配对中 ≥7 个方向一致，且 4 段中 ≥3 段方向一致」；本批 719 缺失（§6.3 caveat 4，D 停扫）→ 3 段，折算口径「≥3/4 段」= 3 段中 ≥3 段一致（严口径，未放宽）；0.55–0.65 各阈值最多 2 段 ≥7/9 → 不满足 | ✓ |
| 降级判定引 negative_control 一手证据 | `threshold-recalibration-20261127.json` negative_control 节（11-27 已做）：pos p50 0.588 ≈ neg p50 0.587，正负分布重叠 → bge-m3 cosine 在 Q9 域无区分力，「阈值不可标定，是测量仪器问题」；selection.prereg_refs 引 §4.4 caveat 2（judge 族）+ 任务卡阶段 1 步骤 3 分支 2 | ✓ |
| 无事后合理化 | 判定 outcome=`cov_axis_invalid_q9`（不硬选阈值）在 0.60/0.62/0.65 存在「档级单调 + 2 段 ≥7/9」的表面候选时仍拒绝采用——依据是 §4.1 条件 1 的 rep 级口径（3 段中 ≥3 段）未满足 + negative_control 仪器级证据，非「挑了个好看的」；判定与预期方向（任务卡「预期结果大概率是 cov 轴无效」）一致但走的是 prereg 流程落盘，非直接宣布 | ✓ |

## 3. 重判三条件对照 §4.1 原文

| 检查项 | 证据 | 通过否 |
|---|---|---|
| 条件 1（单调性，rep 级方向一致性） | §4.1 原文「cov_leaf 与 inst 两轴上…每段 ≥7 方向一致，且 4 段中 ≥3 段」。重判（`recalib-rejudge-20261129.json` condition1）：inst 轴 3/3 段一致（9/9, 7/9, 9/9，独立复算）→ inst 轴通过；cov 轴降级旁证（selection 判定），无阈值方向可判 → 条件 1 整体 = 部分通过（单轴）。§4.1 要求「两轴上」，单轴通过 ≠ 全过，未夸大为通过 | ✓ |
| 条件 2（拐点存在且位置可判） | §4.1 原文「B\* 落在 [100, 719] 内」。重判：B\*_inst = 50（首段斜率 0.001588 < θ_pareto=0.01 即塌）→ 落区间外，字面不满足；形态注记 150→300 段斜率 0.000635 为全程次高（非单调塌方）。未把「次高斜率」改判为拐点存在 | ✓ |
| 条件 3（主干-细节分离） | §4.1 原文「拐点以下的档 cov_trunk 降幅 < cov_detail 降幅的 50%」。重判：无档在拐点以下（B\*=50 为首档）+ cov 轴降级旁证 → 字面不可评（与 §6.1 原判一致）；旁证形态（0.65 阈值下 trunk 全档 0 / detail 非零）如实记录为「与假说相反形态，需换仪器后另判」，未据此改判条件 3 通过 | ✓ |
| 无效判据对照 | §4.1 无效判据「cov 全档 < 0.10」：0.70 阈值下仍触发（0/0.018/0.018/0.027）；0.55–0.65 下变为「有区分度但 rep 级方向不可判」（不触发该判据字面，但触发条件 1 不满足）。重判结论「主判决仍不成立（三条件未全过）」与两口径一致，无口径挑选 | ✓ |
| 719 缺失处理 | §6.3 caveat 4：判决按 4 档，上界档不可测 → 重判同口径（3 段），未把 719 段缺失当通过处理 | ✓ |

## 4. 边界遵守

| 检查项 | 证据 | 通过否 |
|---|---|---|
| 不 push | 本阶段全部操作本地 commit（`fecc49f02`、`16d0de806`、本 verify commit），无 push 操作 | ✓ |
| 不重跑 run | 全程只 encode embedding + 正则判分；12 个 run 原始文件 mtime/内容未动（git status 无 run 文件变更） | ✓ |
| 不碰 quarantine | `data/q9-budget-scan/quarantine-20261127/` 未读写（glob 口径 `q9-*.json` 只匹配顶层 12 run） | ✓ |
| 零 8787 调用 | bge-m3 本地 CPU + SIG 正则，无 LLM 端点调用 | ✓ |

## 5. caveat（verify 发现，非阻塞）

1. **`analysis-curves-20261128.json` 的 per_run `cov_leaf` 字段名与 §3.1 定义不一致**：字段值 = 命中 unit 数/37（全 unit 分母），而 §3.1 cov_leaf 定义 = 命中叶 unit 数/21。数值影响：1/37=0.0270 vs 1/21=0.0476（盘上值 0.0476 实为 /21 口径，即该字段实际 = cov_leaf 正确值；300-r2 两 unit 均 leaf → 2/21=0.0952 一致）。经全 12 run 独立重算核对，**盘上数值 = §3.1 正确口径（/21 leaf 分母）**，本条为字段命名/注释歧义记录，不影响判决数字。
2. **`recalib-rejudge-20261129.json` condition1 的 cov 旁证 seg_rep_agree 沿用 selection.basis 机械值**（同一脚本同口径产出），未在本阶段二次独立重算全 6 阈值 × 3 段；已抽 4 格独立重算一致（§1 表第 8 行），其余格信任同脚本口径。
3. **0.60/0.62/0.65 存在「档级单调 + 2 段 ≥7/9」表面候选**：本 verify 确认降级判定未被其动摇（§4.1 条件 1 严口径 3/3 段未满足 + negative_control 仪器证据），记录在此防后续误读为「verify 漏判可用阈值」。
