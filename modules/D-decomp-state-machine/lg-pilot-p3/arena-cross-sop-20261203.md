# origin: ai
# P5c：04.5 关键判决 arena 交叉接线 SOP（半手动，2026-12-03）

## 为什么是半手动不自动化

04.5 终审的关键判决（尤其"达标/不达标"边界结论）不能只靠同族 judge 自评——实证：graph025 的 c3 判定在 run 间 ok↔contradiction 漂移（同族自评非完全确定，lg-migration-roadmap.md §5）。arena 交叉是环外独立校验的免费通道，但 arena agent mode 走 ego-browser 派发，失败率高（2026-10-22 实证：3 个长任务挂 2 次），全自动接线 = 把最贵的失败模式引进状态机。所以降级：**状态机负责停（interrupt），人/Lead 负责跑 arena（半手动 SOP），结果回填后状态机继续**。

## 触发条件（何时必须走 arena，何时可跳过）

| 场景 | 走不走 | 理由 |
|---|---|---|
| 04.5 终审 gate PASS 且结论是"达标/可发表/可提交"类边界判决 | **必须** | 环外校验缺席 = 置信度封顶"中"（research-redteam 自指环条款） |
| 04.5 终审 gate FAIL 且 rework 已 2 轮 | **必须** | 同族 judge 连续两轮不过可能是 judge 自身偏紧，arena 判一次分清是产物差还是尺子歪 |
| 04.5 结论是"不达标/继续迭代"（非边界） | 可跳过 | 同族 judge 判"不行"的风险是偏严，但偏严只会多干活不会放过坏产物；标"仅相对有效"即可 |
| 02.5 交叉核验的矛盾消解 | 可跳过 | 02.5 本身就有 ≥2 来源门禁，arena 是增强不是必需 |

## 半手动流程（4 步，Lead 在场时全程 <30min）

1. **状态机停**：graph045 的 interrupt 分支触发（`__interrupt__` 非空且 `__next__` 指向 gate）→ lg-status.json events 追加 `{kind:"interrupt", detail:"04.5 关键判决待 arena 交叉"}`。此时图状态已 checkpoint，可随时续跑。
2. **备材料**：从 04.5 产物（`output/04.5-finalreview-*.md`）抽：①被判决的 claim 原文 ②judge 的判定+理由 ③证据链（来源引用）。打包成 ≤20 行的盲审材料（**不给 arena 看 judge 的判定**，防锚定——arena 独立判，比对分歧）。
3. **跑 arena**：走 arena-outsource skill 的 5 步 SOP（ego-browser agent mode，任务书自包含，要求 JSON 输出：`{verdict: pass/fail/uncertain, reasons[], confidence, sources[]}`）。同一材料发 2 轮（不同对战轮次）= 2 个独立回答，满足交叉门禁 ≥2。
4. **回填+继续**：arena 判定 vs 本地 judge 判定比对：
   - 一致 → lg-status.json events 追加 `{kind:"arena_confirm", detail:"一致 pass"}`，`resume` 续跑图
   - 分歧 → **不自动裁决**，events 追加 `{kind:"arena_conflict", detail:...}`，升级给 D（分歧本身是高价值信号：说明 judge 有系统性偏差，进 gap-log）

## 回执最低字段（落盘 `loop-artifacts/stages/04.5/arena-cross/<date>.json`）

`kind: "ralph_web_llm_cross_check"` / `responses[]`（2 条原文）/ `successful_provider_ids[]` ≥2 / `observed_at` ISO 8601 带时区 / `local_judge_verdict` / `arena_consensus` / `match: bool`。

## 已知局限

- arena 失败率：通道挂了就卡在这一步——降级路径=标"仅相对有效"+进 APPROVALS 队列，不阻塞图（checkpoint 在，随时补跑）。
- 盲审材料抽取目前手工——P5b 全管线串联时可加确定性抽取节点（从 04.5 产物按 section 切），本次不做。
- 本 SOP 的"触发条件"表是 Lead 判断（2026-12-03），未经 D 裁——D 若认为"不达标"类也该走 arena，改表即可，流程不变。
