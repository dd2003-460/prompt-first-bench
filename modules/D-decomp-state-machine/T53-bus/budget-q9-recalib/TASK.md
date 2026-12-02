# 任务卡: Q9 阈值重标定 + 重判（设计文档 §4.3 预注册诊断分支）

> 唯一指令来源。设计文档: `tasks/B-pipeline-ablation/stage-ablation/budget-control-experiment-design-20261128.md`（§4.1 三条件 / §4.3 诊断分支 / §6 基础路径判决）。
> 上一单（budget-base-path，commit 1581083bb）判决: 主判决「预算控制成立」本批不成立，无效判据「cov 全档 < 0.10」触发；§4.3 预注册下一步 = COS_THRESHOLD 按 Q9 域 sim 分布重标定 → 重判 §4.1。

## 现状（已核，勿重查）
- `modules/B-pipeline-ablation/data/q9-budget-scan/threshold-recalibration-20261127.json` 在盘，但 **budgets_done 只有 [50, 100]**，150/300 两档 sweep 缺失（当时 scan 未跑完）。
- 同文件 `negative_control`（11-27 已做）: pos p50 0.588 ≈ neg p50 0.587，**bge-m3 cosine 在 Q9 域正负分布重叠、无区分力**（sim 天花板 ~0.69，gold unit 含公式/权重文本语义距离天然大）。
- 评分管线: `modules/B-pipeline-ablation/analyze_q9e_scan.py`（三轴）+ `modules/B-pipeline-ablation/judge_v1.py`（`layer_coverage(nodes, gold_units, model, cos_threshold=...)` 接受阈值参数，默认 0.70）。
- gold: `modules/B-pipeline-ablation/data/gold-q9-units.json`（37 units + 11 gate）。
- 12 真 run 在盘: `data/q9-budget-scan/q9-<budget>-r<rep>-<ts>.json`（50/100/150/300 × 3）。
- **全程零 8787 调用**（bge-m3 本地 CPU embedding，只重算不重跑 SM）。

## 阶段 1 · 03-exec
1. 补全 4 档 threshold sweep（50/100/150/300 × 阈值网格，网格沿用 recalibration 文件的 0.50/0.55/0.60/0.62/0.65/0.70；复用该文件的生成逻辑/analyze_q9e_scan 管线，能复用不重写）。
2. 更新 `threshold-recalibration-20261127.json`: budgets_done=[50,100,150,300]，补 150/300 的 sweep/matrix/gate_sweep（保留 50/100 原值，先核对一致再补）。
3. 阈值选择（必须引用 prereg 依据，不许自由发挥）:
   - 若存在某阈值使 cov 在 4 档上有区分度（非全档饱和 ≥0.80、非全档 <0.10，且 rep 级方向可判）→ 采用该阈值，重算 cov 三轴曲线。
   - 若所有候选阈值下 cov 仍无区分力（结合 negative_control 正负重叠证据）→ 判定「cov 轴在 Q9 域无效，judge 降级为旁证，inst 轴（零 LLM 机械）为主信号」，不硬选阈值。
   - 选择依据逐条引设计文档条款（§4.1 无效判据 / §4.3 / §4.4 caveat 2 judge 族）。
4. 重判 §4.1 三条件（用重标定后/降级后的 cov + 已有 inst/gate 轴），给出重判结论。
5. 每步 commit（只 add 本任务文件，**不 push**）。
- 门禁: py_compile/json 可解析；budgets_done 4 档齐全；阈值选择有 prereg 引用；每改动项有 commit。

## 阶段 2 · 04-verify
1. sweep 数字可复算（抽 1 档独立重算比对）。
2. 阈值选择/降级判定逐条对照 prereg 条款，无事后合理化（对照 §4.3「任何分支触发 = 新实验，不在本批内补救」——本任务是 §4.3 分支本身，不是绕过它）。
3. 重判三条件逐条对照 §4.1 原文。
落盘 `verify.md`（对照表: 检查项 | 证据 | 通过否）。commit。
- 门禁: verify.md 全项有证据 handle；复算一致。

## 阶段 3 · 05-accept
1. 设计文档追加「§6.x 重标定与重判记录」节: 重标定结果（选定阈值或无效判定）+ 重判三条件 + **最终结论一句话: 预算机制在 Q9 域哪些轴是有效证据（cov/inst/gate 逐轴定性）+ 对「预算买细节深度」机制形状的净判决**。
2. 写 `accept.md`（验收对照 + 最终 commit 列表）。commit。
- **不 push。不重跑任何 run。不碰 quarantine-20261127/。不修改 12 个 run 原始文件。**
- 预期结果大概率是「cov 轴无效」（negative_control 已示分布重叠），但必须走完 prereg 流程落盘，不许跳过直接宣布——判决的可防御性靠流程留痕。
- 卡住 >2 轮 → 写 `modules/D-decomp-state-machine/T53-bus/budget-q9-recalib/cc-to-lead.md` 说明卡点，不要硬猜。

## 后续决策（2026-11-29 01:00, Lead 拍板）
**不换 cov 仪器，先扩预算下界**。理由: 条件 2 (B*=50 落 [100,719] 外) 卡在 inst 轴自身, 换 cov 仪器救不了总判决; 扩下界是唯一新信息源 (单调贯穿全域 vs 真拐点在低预算端)。
**执行**: `experiments/stage-ablation/q9_lower_bound_queue.sh` (10/20/30 × 3 rep, 继承 v2 队列幂等/独立ckpt/mtime防STALE, 路径改 main worktree), Hermes 后台追踪 proc_0b08a426f23c, 完成通知。
**跑完后**: 并入 analysis 重算 inst 全 7 档曲线 + B* 位置 → 若 10 档仍单调升 → 「预算单调控制细节深度」全域成立, 收口; 若 10/20 出现饱和/回落 → 真拐点定位, 机制形状细化。
