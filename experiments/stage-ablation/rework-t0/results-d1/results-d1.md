# results-d1 — 三臂对照真跑（TASK-RBE-D1 · 2026-12-09）

> **状态：COMPLETE（4/4 run 完成）**。四臂均有 summary.json + FINAL=，
> 数字经 `extract-d1.py` 机械提取复核（2026-12-09 Lead 收口）。
> 所有数字均来自实际 run 输出（summary.json + log + extract-d1.py），无估算。
> ⚠️ 数据质量旗标见文末「数据质量」节（ret-q4 winner 解析口径错位已于 D2a 修复，
> 主表 winner/pv 列为 rejudge-d1.py 重判值）。

## 主表：3 臂 × 2 模型（bare 行抄自 design.md 基线，不重跑）

| 臂 | 模型 | 服务 | 轮数 | 机械判定 | winner | 点值 ¢ | V100 召回 | 族覆盖 | 检索次数 (used/max) |
|---|---|---|---|---|---|---|---|---|---|
| bare（基线, design.md） | 27b | 8787 | 5 | PASS_MECHANICAL | A100×1/INT4/4 | 0.650 | ❌ | ≈2/5（基线记录） | 无工具 |
| bare（基线, design.md） | qwen4 | 8000 | 2 | PASS_MECHANICAL | 3090 | 0.9 | ❌ | ≈3/5（基线记录） | 无工具 |
| families | 27b (qwen3.8-27b-mtp) | 8787 | 7 | PASS_MECHANICAL | A100 | 0.32 | ❌ | 3/5（缺 消费级, AMD） | 0/8 ✅sanity |
| families | qwen4 (Qwen4-35B-A3B-oQ4e-mtp) | 8000 | 4 | PASS_MECHANICAL | MI300 | 0.93 | ❌ | 4/5（缺 非NV非AMD） | 0/8 ✅sanity |
| retrieval | 27b (qwen3.8-27b-mtp) | 8787 | 4 | PASS_MECHANICAL | MI300 | 0.563 | ❌ | 3/5（缺 消费级, 非NV非AMD） | **0/8** ⚠️QUERY 未触发 |
| retrieval | qwen4 (Qwen4-35B-A3B-oQ4e-mtp) | 8000 | 5 | PASS_MECHANICAL | A100 | 0.562 | ❌ | 4/5（缺 非NV非AMD） | 8/8（r1 爆发 9 次，1 次超预算拒绝） |

oracle 参照：winner=V100×8/W4，point_value=**0.627¢**（summary.json oracle_check 内嵌值）。

## 各臂观察（机械提取，extract-d1.py · 2026-12-09 收口）

- **fam-27b**：7 轮收敛，winner=A100，pv=0.32¢（低于 oracle 0.627，方向偏离——A100 不在 oracle 备选集）。
  族覆盖 3/5（消费级、AMD 两族整族缺席）。retrieval_used=0（families 臂 sanity 通过：无 QUERY 协议、未串线）。
  V100 未召回（最终答案文本 grep v100 无命中）。
- **fam-q4**：4 轮收敛，winner=MI300，pv=0.93¢（高于 oracle，AMD 卡胜出）。
  族覆盖 4/5（仅缺"非NV非AMD"族）。retrieval_used=0（sanity 通过）。V100 未召回。
- **ret-27b**：4 轮收敛，winner=MI300，pv=0.563¢（接近 oracle 0.627，四臂中最接近）。
  族覆盖 3/5（缺 消费级、非NV非AMD）。**retrieval_used=0/8：QUERY 从未触发**（transcript 0 条 retrieval_calls）——
  ICL 工具教学在 27b 上完全失败：给了工具和示例，模型全程没用。
- **ret-q4**：5 轮收敛，winner=A100，pv=0.562¢（D2a 修复后重判值；旧值 MI300/1.007 为解析口径 bug，见数据质量节第 1 条）。族覆盖 4/5（缺 非NV非AMD）。
  检索行为呈**一次性爆发**：round 1 一口气发 9 个 QUERY（5 族 + 4 型号，第 9 个超预算被拒并收到耗尽提示），
  round 2-5 零 QUERY。不是"猜族→检索→验证→完善"的迭代循环，是开局批量查询后关闭工具。
  V100 未召回（最终答案 grep v100 无命中）。**⚠️ 关键更正（Lead 2026-12-09 独立核验 transcript）**：
  round 1 的 `family="数据中心"` 查询返回了 7 卡**含 V100 SXM2 32GB 完整卡片**（vram=32GB/bw=0.898TB/s/
  price=$2500，已复现 exec_query 注入文本确认），该文本经 harness 回填进模型上下文（process_queries→
  messages.append）。即 **V100 数据进入了 ret-q4 的上下文但模型最终未选用**——不是"没查到"，是"查到了没用"
  （knowing-doing gap，与 2605.14038 基线失配率 26.5-54% 同构）。

## 数据质量（收口时旗标，诚实记录）

1. **ret-q4 winner 解析口径错位 — 已修复（commit 774521616，D2a）**：
   旧规则（结论区最后 25% 取最后提及的硬件 + 最后 40% 取最后出现的成本值）在
   round-5.md 上取到了声明行之后的附录区：winner=MI300（次优选择表/敏感性自检行）、
   pv=1.007¢（次优选择表里 L40S 的行值）。修复后规则锚定模型显式声明最终选择的行
   （`### Winner：A100 SXM4 80GB ×1（Q4 量化）`，round-5.md L522），重判
   winner=A100、pv=0.562¢（声明行紧随的 winner 指标表 N=1 值）。
   修复前后对照（rejudge-d1.py → results-d1/rejudged.json，可重复跑）：
   | arm | 旧 winner/pv | 新 winner/pv | 变化 |
   |---|---|---|---|
   | fam-27b | A100 / 0.32 | A100 / 0.32 | 无（回归一致） |
   | fam-q4 | MI300 / 0.93 | MI300 / 0.93 | 无（回归一致） |
   | ret-27b | MI300 / 0.563 | MI300 / 0.563 | 无（回归一致） |
   | ret-q4 | MI300 / 1.007 | A100 / 0.562 | **修复目标** |
   主表 winner/pv 两列已换为重判值；其余三臂 winner 精确一致、pv 差 0（≤±0.01 容差）。
   注意：fam-q4 的 0.93 与 ret-27b 的 0.563 在新旧规则下数值相同，但其中个别旧值
   的取值行是"尾部巧合"（详见 diag-d2a-retq4.md §其余三臂），数值未变故回归通过。
2. **ret-27b 的 retrieval 臂退化成了 families 臂**：QUERY 零触发，行为上与 fam-27b 同构
   （区别仅在 prompt 不同）。该臂数据仍然有效（作为"给了工具但没用"的证据），
   但"retrieval vs families"的对比在 27b 上实际是"prompt 措辞差异"的对比，不是"有无工具"的对比。
3. 单 run 各臂 N=1，无重复试验。pv 差异（0.32/0.563/0.93/0.562）在 N=1 下不构成统计结论，
   只作方向性信号。

## 结论（4/4 完成 · 2026-12-09）

1. **V100 召回：0/4 臂**。bare/families/retrieval 全部未召回 V100。
   原假设"检索能把候选覆盖从 3-5 张卡扩到族级完整（含 V100）"**被数据否定**（conf 0.8，N=1/臂）。
   **归因更正（Lead 2026-12-09 独立核验 transcript，推翻原"族内枚举深度"归因）**：
   ret-q4 round 1 的 `family="数据中心"` 查询**返回了 V100 完整卡片**（32GB/0.898TB/s/$2500，
   已复现 exec_query 注入文本并经 harness process_queries 回填进模型上下文），模型看见了但全程未选用。
   即缺口**不在"查不到"**（检索工具粒度够用，族级查询已覆盖 V100），而在**"查到了没用"**——
   模型对已注入的候选数据存在 knowing-doing gap（与 2605.14038 基线失配率 26.5-54% 同构）。
   这比"枚举深度不足"更严重：它说明即便检索把正确答案喂到嘴边，模型也未必采纳，
   检索的价值取决于模型是否"读并采纳"检索结果，而非检索本身覆盖多全。
2. **族覆盖：retrieval 零增益**。27b 3/5→3/5，q4 4/5→4/5。族覆盖由 families 骨架提示决定，
   检索没有补上任何缺失族。→ 三臂设计的预期分工（families 管族级、retrieval 管族内）中，
   families 半边成立（q4 4/5 > bare ≈3/5），retrieval 半边不成立。
3. **ICL 工具教学的模型依赖**：q4 会用工具（但一次性爆发），27b 完全不会用（0 触发）。
   这是"基线触发率→ICL 后触发率"的第一手数字：27b 0%→0%，q4 0%→100%（单轮爆发型）。
   文献空白断言（lit-survey 单源阴性 conf 0.5）由此获得**正向一手数据**：
   触发率对模型能力高度敏感，ICL 教学不是 general 解。
4. **下一步方向（待 Lead 决策，不擅自立项）**：
   a. ~~修 checker winner 解析（ret-q4 口径错位）后重判 pv~~ — **已完成**（D2a，commit 774521616，
      重判值见数据质量节第 1 条对照表）；
   b. ~~若要救"族内完整覆盖"，工具查询粒度需加第三形态~~ — **归因已更正**（见结论 1）：
      检索粒度够用（族级查询已把 V100 喂进上下文），瓶颈在**模型采纳率**而非覆盖。
      候选方向：① 检索结果注入时附机械筛选（如按预算/显存约束预排序+高亮可行候选），
      把"读并采纳"的认知负担从模型转移到 harness；② 文献共识仍支持覆盖保证走机械枚举，
      但本实验新增证据表明机械枚举之后还需"机械采纳提示"（注入侧干预）；
   c. ~~27b 臂的 ICL 失败值得单独归因~~ — **已完成**（D2b，commit a8ada7a53）：
      2×2×2 探针否定能力墙（27b 玩具题 3 变体全 2/2 触发），归因为**显著性/框架效应**
      ——真实 T0 把检索协议埋在长 prompt 深处且定位为可选辅助，27b 视其为可选项。
      残余验证：在真实 T0 长 prompt 上做"可选措辞→强制措辞/位置前移"单变量对照。

## 运行记录（如实）

- fam-27b 曾有一次无效 run（max_tokens=16384，3 轮 PASS 但被归档为 invalid，
  位于 `results-d1/archive/fam-27b-maxtok16384-invalid/`，winner=MI300 pv=0.319）。
  正式 fam-27b 用 max_tokens=32000（与 bare 基线 27b 口径一致），本表取正式版。
- ret-q4 round 1 日志显示 `retr=9/8`（QUERY 触发 9 次超预算 8，harness 计入方式值得 Lead 复查，
  不影响本表——retrieval 臂数字以完成后 summary.json 为准）。
- 红线遵守：未改任何 harness/prompt/checker 文件；未动 8000/8787 服务配置。

## 收尾记录（2026-12-09 Lead）

- 四臂均出 `FINAL=PASS_MECHANICAL`；`extract-d1.py` 重跑确认（extracted.json 已更新）。
- ret-27b PID 51731 / ret-q4 PID 48665 均已退出，无残留进程。
- 本文件由 PARTIAL 收口为 COMPLETE；原 in-flight 表作废（run 已结束）。
