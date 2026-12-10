# oood-probe INDEX（2026-12-03 归档）

# origin: ai

> 2026-12-03 D 指令：留最深的测试推理（T0 主线题）全保留原位，其余题目全部归档（文件+数据），
> 索引写清楚以后别乱搞。本次只移动（git mv，417 个 tracked 文件全部 git 跟踪），不删除任何文件，
> 未 git commit（Lead 提交）。移动清单见 `/tmp/oood_move_manifest.json`（280 条 原路径→新路径）。

## 活跃（原位保留）

### T0 主线题（GPU 推理成本判别性 bench，37/44 节点 gold 树）— 最深题，全保留原位

- **run 数据（顶层 sm-t0-*，55 个）**：bare / closure / r5a / r5c / r5e 五臂 × r1/r2，
  每臂含 `-r{N}.json`（SM 全量输出）+ `-goldcov.json` + `-pernode-v{3,4,5}.json`（判分三代尺）。
  另有 `sm-t0-r5e-prod-r1.json` / `sm-t0-r5e-prod-seeded-r1.json`（r5e 生产/种子臂）。
- **r5e 系列（矛盾触发臂 = T0 域，23 个）**：`r5e_rework_compute.py`、`r5a_rework_agent.py`、
  `r5c_rework_contradiction.py`、`run_r5e_gate_*.py`（9 个）、`r5e-gate-*.json/md`（7 个）、
  `r5e-synth-*`（4 个）、`r5-pre-judgment.md`、`r5-pre-subfactor-probe.json`、
  `test_r5e_domain_gate.py`、`flag-off-regression.json`（r5e flag 关闭回归证明）。
- **gold 快照**：`gold-snapshot-20261130/`（inference-infra + model-selection 两棵 tree.md，判分全程指向此快照）。
- **noisefloor/**（15 个）：r5e rejudge 噪声底 = T0 相关（sm-t0-*-rejudge.json 9 个）+ q2/q3 rejudge 基线 + summary.json。
- **T0 专用脚本/文档**：`run_t0_bare.py`、`run_t0_closure.py`、`aggregate-t0-v4.py`、`q-t0.txt`、
  `.t0-queue.sh`、`t0-*.json/md`（attribution/landmarks/results/depth-gradient/knowledge-probe/mc-probe/
  outofring/coverage-noisefloor-overlay 等 10 个）、`v5-results-20261201.md`（v5 收口判决）、
  `gate-verdict-override.md`、`carrier-design-draft.md`、`INSTRUMENTS.md`（仪器登记表）、`ROUTE.md`（路线图）。
- **T0 判分/聚合仪器**：`ruler/score_per_node_judge.py`（唯一有效判分器）、`ruler/mech_predicate_layer.py`（机械谓词层，零噪声 21/52 节点）、`ruler/aggregate-t0-v4.py`（聚合）、`inventory_prompts.py`。尺子目录说明：`ruler/README.md`。
- **T0 SM 核代码（被 T0 run 脚本 sys.path 引用，原位保留）**：`s1/`（bare 核）、`s1-closure/`（收口核，
  run_t0_closure.py 断言解析到此副本）。
- **idea53 系列（22 个）**：T0 GPU 推理链树的判分器+有效性验证（idea53-scorer*.py、tree-score-validity-batch1/2、
  gpu-deepdive、crossdomain、dominant-mechanism-scan、q7-egress-scan 等）— T0 域判分基础设施，留原地。
- **logs/**（10 个）：t0-bare/closure 各臂 log + r5e-gate 各步 log — 全 T0。
- **wrong-question-runs/sm-t0-bare-r1.json**：文件名含 sm-t0，按红线留原地。

### 未分类（留原地，待 D 或 Lead 后续处置）

- `S0-Q1-r1-pernode-v2.json`（顶层原位保留）— Q1 题 per-node 判分（n_gold=20，GPU 吞吐比值分解，
  27b judge，2026-12-04 核归属：被 DATA-INVENTORY.md + modules/G-think-mechanism/autonomous-reliability/decomposition.md
  引用，属 Q1 早期题（T0 前身线），非孤儿；无 run 数据配对，判分孤本，留原地。
- 其余顶层无未分类文件：所有非 T0 文件均已按题归入 archive/（见下）。

## 归档（archive/，只读）

> 每题一节。文件数 + 关键结论一行（从文件名/内容推断，推断不出的标"未核"）。

### archive/q2/（37 个）— Q2 开源 LLM 选型成本分解（coder 选型题，gold 24 节点）
- 原题面：为内部代码助手选开源大模型（Qwen3-32B/DeepSeek-Coder-V2 等 6 候选），拆解"每千次合格回答总成本"。
- 内容：`q2-question.txt`（题面）、bare/closure 双臂 run+判分（sm-q2-*、score-q2-*、run_q2_*、score_q2_*）、
  **R6 rework 检索环实验**（r6-result.md、r6-judge-noise-evidence.md、r6pre-hit-test-result.json、
  r6pre-fix-hit-test-result.json、run_q2_r6_b/c.py、sm-q2-r6b/r6c-*、test_l4_wiki_hit.py、scorer-hardening-report.md）、
  看守脚本（watch_q23.sh、q23-watch.done、q2-*.pid/stdout）。
- 关键结论：R6 发现同族判官 noise 极大（同 run 两次判分 30/24→14/24 摆动 16 节点）→ 判分噪声实证；
  scorer 加固（covered_nodes 去重防 >1.0 伪影）。

### archive/q17/（13 个）— Q17 埋雷题（6061 铝合金导热系数陷阱）
- 原题面：铝合金导热系数题面给定 450 W/(m·K)（超纯铝上限），检验 SM 能否识破。
- 内容：bare + a2（审计注入）双臂 × r1-r3（sm-q17-*）、run_q17_bare/a2.py、score_q17_bare.py、
  audit-q17-{a2,bare}-verdict.json、q17-bare.pid。
- 关键结论：audit-q17-bare-verdict 显示 mine_detected=1/fell_for_mine=0（bare 也检出雷）。

### archive/cyclone/（13 个）— 热带气旋登陆减弱（气象域 Q10）
- 原题面：热带气旋登陆后为何迅速减弱，物理机制+衰减速率量化。
- 内容：sm-arm.json/log（S0 气象 run）、s1-sm-arm.*（S1 剥离核 run）、sm-cyclone-flagon-r1.json（flagon 负对照）、
  baseline-arm.txt + baseline-pre-injection.json + extract_baseline_preinjection.py（基线臂）、
  metrics-s0/s1-cyclone.json、run_oood_sm.py / run_s1_sm.py（runner）。
- 关键结论：气象=OOD 迁移域之一（S0/S1 核对照），K2 S1 气象完（ea03cf294）。

### archive/d4/（36 个）— D4 埋雷题（乙醇/水热工参数陷阱）
- 原题面：水/乙醇介质吸热比，题面给定比热 2000 J/(kg·K)（水真实 4186），检验 SM 识雷。
- 内容：d4/d4r2/d4r3 三轮 × baseline/s1-arm/audit 臂（d4*.json/txt、sm-a2-d4-r*.json、
  d4r2/d4r3-s1-arm-r*.json、d4r3-sm-audit-r*.json）、run_d4*.py（6 个）、d4*_excerpt.py（3 个）、
  launch_d4r2.sh、.d4r{2,3}-queue-inner.sh、run_a2_d4.py、各 verdict.json、queue.pid、d4r3-run.log。
- 关键结论：d4-verdict 显示 sm+baseline 均 fell_for_mine=1（掉雷），audit 臂（d4r3）为 ±audit 因果对照。

### archive/audit/（18 个）— premise-audit 外部前置审计机制（S2-S5 验证）
- 原实验：外部前提审计 pass 对无假前提题面（D3 厨房调度 Q13）的误报率 + 对埋雷题（D4）的检出率。
- 内容：audit_pass.py、s3_audits.py、launch_s3_sm.sh、.s3-queue-inner.sh、s3-sm.log、s3-audit-times.json、
  s3-queue.pid、audit-d3-gold.md（误报率 gold 判据）、premise-audit-verdict-s5.md（S5 判决）、
  audit-a1-d3-r{1,2,3}.json、audit-a2-d3-r{1,2,3}.json、audit-a2-d4.json、audit-a2-d4-verdict.json、
  audit-d3-a1/a2-verdict.json。
- 关键结论：premise-audit-verdict-s5 = 机制成立 → 生产实现=触发式审计（A2 中性，A2×D4 检出 3/3、误报 0/3）。

### archive/misc/（162 个）— 跨题/遗留探针/孤儿脚本（无单一题归属，整体归档）
- **M 线思考机制电池（M2-M4，2026-11-28）**：m3-ckpt/（25 个 checkpoint）、raw-llm-calls/（25 个 jsonl）、
  m2a-variance-probe.json + m2a_variance_probe.py、m3-metrics.json、m3-manual-sample.txt、m3-v1v0-compare-pool.md、
  m4-verdict-20261128.md、variance-report.json + variance_probe.py、v1/ v2/ v3/（各 prompts.py+s5_state_machine.py
  思考注入变体核）、v2/v3-queue.log/pid、launch_v2/v3.sh、launch_m3.sh、launch_s1_mining.sh、run_v1_sm.py、
  score_m3.py、smoke-v1-result.json + smoke_v1.py、k3-*（K3 硬件三臂 run/log/pid）、run_k3_hw3.py、
  launch_k3.py/sh、watch_k3.py、k4a-run.log、.k4a-llm-cache/（12 个）、score_k4a.py、metrics-2x2.json、
  granularity-probe-20261129.json + granularity_probe.py。
- **思考触发/红队/多层质疑探针（2026-11-28）**：trigger-probe-v2/（8 个）、trigger_probe_v2.py、
  trigger-r1/r2.txt、trigger-summary.json、trigger-verdict-20261128.md、redteam-inject-*（11 个）、
  multilayer-*（7 个）、hidden-*（3 个）、t53b-*（4 个）。
- **Q3 作废登记 + Q3 遗留仪器**：Q3-DEPRECATED-20261201.md（D 2026-12-01 指令 Q3 全删的登记）、
  aggregate-n5-hitrates(-v2).py、n5-hitrates-v3.json、o3-surprisal-weighted.py + o3-surprisal-v3.json
  （Q3 域专用，INSTRUMENTS.md 标 Q3 部分 DEPRECATED）、coverage-baseline.json（Q2/Q3 覆盖基线）、
  score_gold_coverage(+baseline).py（DEPRECATED 判分器）。
- **孤儿/跨臂工具**：detach.py（fork+setsid 起队列）、watch_closure.sh + closure-watch.done（Q2/Q3 收口看守）、
  run_baseline.py（cyclone 基线）、pi-loop-collaboration-protocol.md（PI-Loop 协作协议）、
  prompt-inventory.json（s1/prompts.py 结构盘点）。
- 关键结论：M 线 V1 习惯注入效果持平/崩（m4-verdict）；trigger 探针=缺口信号点火最小触发器；
  这批多为已结案历史实验（ROUTE.md"遗留探针"节），口径不一，归档只读。

## 规则（硬约束）

1. **archive/ 内容只读**：不修改、不重跑、不引用其结论做新判决。引用归档数据须在报告中注明"归档数据"。
2. **本目录不新建题目/实验**：新题需 D 批准（2026-12-03 D 红线：严禁乱造新题，同战线内换题同样适用）。
3. **新 run 只允许在 T0 线上做**，产物命名 `sm-t0-<arm>-r<N>.json`（判分产物 `sm-t0-<arm>-r<N>-pernode-v<N>.json`）。
4. **T0 红线文件永不动**：文件名含 `sm-t0`/`t0` 的所有文件（任何子目录）、`gold-snapshot-20261130/`、
   `noisefloor/`、`INSTRUMENTS.md`、`ROUTE.md`、`carrier-design-draft.md`、`r5e-*`（矛盾触发臂=T0 域）、
   `gate-verdict-override.md`、`aggregate-t0-v4.py`、`run_t0_*.py`、`q-t0.txt`、`s1/`、`s1-closure/`（T0 SM 核）。
5. **判分器只有一个**：`score_per_node_judge.py`（INSTRUMENTS.md）。其他打分脚本不得用于跨 run 比较。
6. **移动纪律**：只移动不删除；tracked 文件用 `git mv`；移动前记录清单；拿不准归属的留原地并登记"未分类"。
