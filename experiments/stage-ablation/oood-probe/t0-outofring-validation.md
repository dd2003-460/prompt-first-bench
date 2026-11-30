# T0 判决链 · 环外校验 spec（2026-11-30）

# origin: ai
> 触发：research-redteam 新增「自指环」判据（2026-11-30）。T0 四臂判分 + 归因标注
> 全是同族 27B，关键边界判决（to_gold=false / methodology gap 占比）无环外校验
> = 置信度封顶「中」。本 spec 定义最便宜的环外探针，归因 sub 出结果后一发启动。

## 待校验的两个判决（都属同族自判）
1. **coverage 判决**：4 臂 22-25/37，to_gold=false（judge = 同族 27B）。
2. **归因判决**：18 miss 节点 knowledge vs methodology gap 占比（judge = 同族 27B sub）。

## 环外探针（按性价比排序，取 ① 即可，② 为升级）
### ① 异族 judge 重判 1 个 run（最便宜，先做这个）
- 对象：`sm-t0-bare-r2.json`（4 臂里最好，23/37，landmark 3/4）——挑最好的判，
  若异族 judge 连最好的都判不到 gold，则 to_gold=false 稳健；若异族判更高，
  说明同族 judge 系统性压分，coverage 判决要重估。
- 方法：arena（异族模型）独立对照 37 节点 gold 树判 coverage + 4 landmark，
  不告诉它同族 judge 的分数（避免锚定）。
- 输入：`pfb/bench/rubric-v3/ablation/gold-tree.md` + 该 run 模型完整答案正文。
- 产出：异族 coverage X/37 + landmark Y/4 + to_gold 判定 + 与同族分的 delta。
- 判读：delta ≤ 2 节点 = 同族 judge 可信，coverage 判决升「高」；
  delta > 2 = judge 有偏，coverage 轴本 harness 存疑，T0 结论降级。

### ② 归因判决环外复核（① 通过后做）
- 对象：归因 sub 标的 methodology gap 节点里最关键的 3 个。
- 方法：arena 独立判「27B 是否知道该概念」——直接问异族模型该概念，
  对照 27B 探针回答。异族认为「这是常识级、27B 应知道」而 27B 探针答不出
  → 支持 methodology gap；异族也认为「偏门」→ 支持 knowledge gap。
- 产出：3 节点的环外归因 + 与 sub 归因的一致率。

## 终止判据联动
- 只有当 ① 确认同族 judge 无偏（delta≤2）**且** 归因 methodology gap >50%
  **且** ② 环外复核一致率 ≥2/3，「方法论不成立」才成立（置信度高）。
- 任一环外探针翻盘 → 结论降「中」，标 [待环外复核]，不触发终止。

## 状态
- [x] 归因 sub（sa-0-38be2ca5）出 t0-attribution.json — **但探针被 Lead 阴性对照推翻**（假阳性 3/4 + 探针不稳定），归因降级 indeterminate，终止判据不触发（2026-11-30）
- [x] 归因换探针：MC 选择题格式（现成标准）— **Lead 复核推翻**：18/18 正确项全是最长选项，"选最长"启发式即满分 → length bias 无判别力，归因维持 indeterminate。**同族 knowledge probe 路线关闭**（verbalized/配对/MC 三路线全被混淆变量证伪），归因判决唯一干净路线 = arena 异族 oracle（spec ②）
- [x] ① arena 重判 sm-t0-bare-r2（coverage 判决环外校验）— 首轮 **24/37 + landmarks 3/4**（delta=0，但 D 质疑后发现锚定风险面：arena 绑定分支含本地判官分数）。**阴性对照（干净分支 tasks/t0-outofring-sanitized@b993242af）2026-11-30 23:4x 回来：25/37 + landmarks 2/4 + to_gold=false**。两轮差 ±1 节点（SHARED 卡价节点 N-1.3.2 边界翻转），miss_reasons 措辞两轮独立 → 首轮 delta=0 按预注册降级不计入证据，第二轮 delta=1 ≤ 2 单独满足原 spec 判据（异族 delta≤2=同族 judge 可信）。to_gold=false 对锚定与否两种解释均不变（24/25 ≪ 30 阈值）。落盘 `t0-arena-outofring-r2.json`（round2 + cross_round_diff + 会话 URL 可复核）
- [ ] ② 归因判决环外复核（等可判的归因出来后）— 唯一干净的归因路线，未执行
- [x] 终止判据联动结论：① 由第二轮（干净分支 delta=1 ≤ 2）满足 + 归因 indeterminate + ② 未执行 → **三条件未全满足，终止判据不触发**；T0 coverage 判决（to_gold=false）置信度升「高」（coverage 轴，异族两轮 24/25 均远低于 30 阈值，判决对锚定解释不敏感）；landmark 轴 judge 间噪声 1 档（3/4 vs 2/4），该轴置信度「中」
