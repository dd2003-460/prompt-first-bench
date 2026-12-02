# 任务卡: Q9 inst 轴换仪器 v2.1（LLM 判分 + 三指标 + 重判三条件）

> 唯一指令来源。设计文档（已冻结）: `modules/D-decomp-state-machine/T53-bus/budget-inst-v2/DESIGN.md`（v2.1，含网页 LLM 交叉验证回执 `web-llm/design-review-20261129.json`）。
> 触发: D 2026-11-29 指令「确认实验真的没有问题再跑」→ v1 正则 inst 仪器审计证伪（commit 9650348ad: 长度混淆 r=0.91 / 12 叶零命中 / J7·J16 循环匹配）。

## 现状（已核，勿重查）
- 12 真 run 在盘: `modules/B-pipeline-ablation/data/q9-budget-scan/q9-<budget>-r<rep>-<ts>.json`（50/100/150/300 × 3，各 3 rep）。run 结构: `{"nodes": [{"claim": "...", ...}], ...}`，文本 = 所有节点 claim 拼接。
- 21 叶判据: `modules/B-pipeline-ablation/research/q9_gold_signatures.py`（SIG 表，jid + 概念正则 + 实例化正则；本任务只用 jid + 概念描述，正则不再用于判分）。
- 8787 调用接口（复用 `q9_llm_judge_coverage.py` 模式）: `http://127.0.0.1:8787/v1/chat/completions`，model=`qwen3.8-27b`，temperature=0，urllib。
- 重判口径参考: `research/q9_recalib_rejudge.py`（rep 级方向: 9 rep 配对 ≥7 一致；B* 算法参考 `data/q9-budget-scan/analysis-curves-20261128.json` 的 bstar 节）。
- 设计文档 §3 rubric / §4 判分协议 / §5 门禁 G1-G6 是唯一判据来源，**不得自行改档**。

## 阶段 1 · 03-exec
1. 写 `research/inst_v2_judge.py`:
   - 输入: run json 路径 + 批次叶列表（5 叶/批，批内随机序，种子记录在案）。
   - prompt: 完整 run 文本 + 该批叶的判据表（DESIGN §3 全条款 + 每叶概念描述 + 2 分排除条款 + 三元组要求 + 引用 ≤250 字）。
   - 输出: 严格 JSON `{jid: {score, evidence, triple, position}}`；解析失败重试 1 次，再失败记 `parse_error` 并跳过该批（不得静默给 0 分）。
   - 幂等缓存: 按 (run, batch_seed) 缓存到 `data/q9-budget-scan/.inst-v2-cache`，重跑不重复调用。
   - 2 分但缺三元组 → 程序自动降 1 分（DESIGN §3 证据约束）。
2. 跑 12 run 主判分（60 批），落盘 `data/q9-budget-scan/inst-v2-judge-20261129.json`（逐 run 逐叶 score/evidence/triple + 三指标 coverage/depth/cond_depth）。
3. 跑门禁 G1-G4（DESIGN §5）:
   - G1 数字剥离: 300-r1 剥离含数字/单位的行 → 重判 → 2 分叶数降幅 ≥50%?
   - G2 语义破坏: 300-r1 参数与公式错配（机械置换数字）→ 重判 → 降幅 ≥50%?
   - G3 正控: 50-r1 注入 1 个完整计算实例（对应 1 个 0/1 分叶）→ 重判 → 该叶升 2 分且其余叶变动 ≤2?
   - G4 稳定性: 50-r1/150-r2/300-r1 重判第二遍 → 逐叶一致率 ≥80% 且 QWK ≥0.70?
   - 落盘 `data/q9-budget-scan/inst-v2-gates-20261129.json`（逐门禁数值 + pass/fail）。
4. 每步 commit（只 add 本任务文件，**不 push**）。
- 门禁: py_compile 过；judge 文件 12 run × 21 叶齐全（parse_error 批 ≤2，超出 → 写 cc-to-lead.md）；G1-G4 数值落盘。

## 阶段 2 · 04-verify
1. 抽 2 个 run（50-r1, 300-r2）独立重算三指标，比对 judge 文件。
2. G5 跨家族校验: 网页 LLM 判分结果已由 Lead 预跑落盘（`modules/D-decomp-state-machine/T53-bus/budget-inst-v2/web-llm/`，若缺失 → 写 cc-to-lead.md 说明，不自己开浏览器）；计算 QWK + 0/1、1/2 边界混淆矩阵，落盘。
3. G6 长度控制: r(depth,chars) / r(cond_depth,chars) 计算 + 若触发截断对照则执行。
4. 落盘 `verify.md`（对照表: 检查项 | 证据 | 通过否）。commit。
- 门禁: verify.md 全项有证据 handle；复算一致。

## 阶段 3 · 05-accept
1. 重判 §4.1 三条件（DESIGN §6: cond_depth+coverage 双轴；条件 3 维持"仪器无效待换"）+ 三层结论框架（①预算→coverage? ②预算→cond_depth? ③控制长度后深度效应仍在?）。
2. 落盘 `data/q9-budget-scan/recalib-rejudge-v2-20261129.json` + `analysis-curves-v2-20261129.json`。
3. 设计文档追加「§8 执行记录」: 门禁结果 + 三层结论 + 最终判决一句话。写 `accept.md`（验收对照 + commit 列表）。commit。
- **不 push。不重跑任何 SM run。不碰 quarantine-20261127/。不修改 12 个 run 原始文件。不修改 DESIGN.md §3 rubric（发现 rubric 有歧义 → 写 cc-to-lead.md，不自行解释）。**
- 卡住 >2 轮 → 写 `modules/D-decomp-state-machine/T53-bus/budget-inst-v2/cc-to-lead.md`，不要硬猜。
