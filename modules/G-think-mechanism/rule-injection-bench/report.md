# origin: ai · 2026-12-08 · 五段注册（结论据 2026-12-08 对 38 个 per-run 文件的复算 + 脚本审阅）
# report — rule-injection-bench

## 结论

1. **短注入（A1）总体优于无注入（A0）与长注入（A2）**：7.93 vs 6.62 vs 6.60（n=15/8/15）。支持 P1（剂量有效），A2 未优于 A1 ⇒ P2 方向上成立（长注入无额外收益）。
   指针：`experiments/rule-injection-bench/results/A*_T*_r*.json`（38 文件复算，见 data.md 复算表）（conf 0.4：n 小 + 非均衡 + 同族 judge）。
2. **A2 长注入在 T4（来源溯源）显著劣化**（3.33 vs A1 10.00 / A0 无数据）：23496 字符注入下来源溯源行为崩坏，2/3 run 零分——长注入稀释/干扰效应最硬的单点证据。
   指针：`experiments/rule-injection-bench/results/A2_T4_r{1,2,3}.json`（judge_reason 字段逐条可读）（conf 0.5：n=3，但方向极端）。
3. **T3（调研）在所有臂饱和（10/10）**：该任务对注入剂量不敏感，不能作为剂量效应的判据任务。
   指针：`experiments/rule-injection-bench/results/A{0,1,2}_T3_*.json`（conf 0.5：A0 仅 n=2）。
4. **4 个零分 run 疑似输出退化而非规则违反应**（response_chars 数千字符但 score=0），需在后续实验中加退化检测（重复块+无答案块，参照 T-PUB-1 线的 degeneration_detector 思路）。
   指针：`experiments/rule-injection-bench/results/{A1_T5_r3,A2_T4_r1,A2_T4_r3,A2_T5_r2}.json`（conf 0.5，未逐条人工核 response 全文）。

## 效度威胁（未闭环，阻断升级为统计结论）

- **judge 同族**（27B 评 27B）：无对照组，self-preference 无法排除——对照实证见 A-eval-infra/mechanical-judgment 单元 report（T38 本地 27B judge 26/26 全 10/10）。
- **scores.json 陈旧**（3 行 vs 38 文件）：历史上无人重算汇总，本单元 data.md 的复算是首次全量汇总。
- A0 臂非均衡（8/15 run）：缺 T4/T5 全部 rep，臂间对比在 T4/T5 上不成立。

## 缺口

- 异族 judge 重评（battle 通道）未做；
- 注入内容×任务对应关系未登记（哪个臂注入哪几条规则）；
- 未设 per-rep seed，r1-r3 独立性弱。
