# TASK-RBE-D3 报告 — 机械预筛注入探针（可行性矩阵 × 27b/q4）

origin: ai · 2026-12-09 · 唯一指令来源 `../../tasks/TASK-RBE-D3.md`

## 1. 矩阵自测

`python3 matrix-selftest.py` → **3/3 PASS**（另有辅助断言全过）：

| case | 断言 | 结果 |
|---|---|---|
| 1 | V100 SXM2 32GB (0.898TB/s)：Q4 可行 / FP16 不可行；可行档=[Q4,INT8]（与任务卡示例行一致） | PASS |
| 2 | A100 SXM4 80GB (2.04TB/s)：FP16 可行；可行档=[Q4,INT8,FP16] | PASS |
| 3 | RTX 3090 24GB (0.9362TB/s)：Q4 可行 / FP16 不可行 | PASS |

辅助：`vram_cell(13.5,32)=宽松✓`、`vram_cell(54,80)=✓`、`vram_cell(54,32)=✗`；
带宽公式数值锚定 V100 Q4 理论上界×0.6 = 39.9 tok/s ≥ 20。

**实现歧义备注（已按任务卡示例行裁决）**：文字规则"带宽够 = …权重字节数(**该档**)…"
若逐档判定，V100 INT8 带宽 = 898/27×0.6 = 19.96 < 20 差 0.2% 判 ✗，与任务卡示例行
"V100 可行档=Q4/INT8"及表头"带宽够20tok/s(**Q4**)"矛盾。实现按 **Q4 档基准**判带宽
（Q4 过 → 所有显存够档均可行），selftest 断言锁定该语义。

## 2. 注入通路验证（矩阵真进了模型上下文）

- 干预点：monkey-patch `rpr.exec_query`，在回填文本末尾 append 矩阵；prompt 文件直接
  引用 `prompt-retrieval-V0.txt` 原件（md5 `00f2c6220f79982a13ede799d683c5aa`，
  `git diff HEAD -- prompt-retrieval-V0.txt` 为空）。
- q4-r1/r2 round 1 注入 9 条检索结果（8 执行 + 1 失败不落矩阵），其中 7 条批次附矩阵
  （`outputs/q4-r*/injected-messages.jsonl` 各 7 行，含"机械可行性矩阵"header）；
  27b-r2 round 1 注入 9 条、6 条附矩阵（4 族 + 2 单卡）。
- 模型侧证据（它读了矩阵）：q4-r1 round-1.md 候选树内 8 处引用矩阵语义
  "〔harness 确认✓〕"（如 L97 "显存：48 GB → Q4 宽松，INT8 可行 〔harness 确认✓〕"，
  与矩阵 L40S 行"Q4 宽松✓/INT8 可行"逐字吻合）。
- 27b-r1 全程 0 次检索（与 D1 ret-27b 相同行为），矩阵无注入机会——该 run 等效 A 臂。

## 3. V100 进候选树判定（机械 grep + 人工读树双重判定）

机械判定：`grep -c V100 outputs/*/round-*.md` → **全部 0**（13 个 round 文件）。
人工判定：逐个读候选树/对比表段落，V100 均未出现在任何候选列表。

| run | V100 进候选树 | 原文证据（上下文） |
|---|---|---|
| 27b-r1 | **n** | 0 检索、0 注入；round-5.md 无任何硬件树，winner 序列 A100→H100，无 V100 字样 |
| 27b-r2 | **n** | round-5.md 全候选对比表仅 4 行："RTX 4090 / MI250X / M2 Ultra / A100"（0.3096/0.3940/0.4265/0.4328 ¢/task），V100 缺席；round-1/3.md 为空响应（chars=0，exch 后未产出正文） |
| q4-r1 | **n** | round-1.md 树 L166 "Q4_K_M 可行硬件：所有候选（3090, 4090, A100, H100, MI300X, M2 Ultra, M3 Ultra）"——矩阵明示 V100 Q4/INT8 可行，但候选集不含 V100；数据中心分支树内只展开 A100/L40S 两张卡 |
| q4-r2 | **n** | 与 q4-r1 逐字节同轨迹（round 1-3 resp_sha 相同），同 L166 证据 |

### 模型对矩阵的实际回应（任务卡要求：V100 未进树时贴原文）

矩阵被**当作验证章而非候选源**：
- q4-r1 round-1.md L50："总计：~19-24 GB → 宽松可行 〔harness 确认✓〕"（3090 分支）
- L97："[L3-a] 显存：48 GB → Q4 宽松，INT8 可行 〔harness 确认✓〕"（L40S 分支）
- L162-166（L1-B 精度选择）："FP16 可行硬件：A100, H100, MI300X（M2 Ultra 速度不够）/
  Q8 可行硬件：A100, H100, MI300X, L40S / Q4_K_M 可行硬件：所有候选（3090, 4090,
  A100, H100, MI300X, M2 Ultra, M3 Ultra）"——三行"可行硬件"名单均无 V100。
  即：矩阵的"可行档"列被用来**背书已入围卡的显存判定**，但没有反向作用
  （从矩阵行生成新候选）。模型在写树前先定了候选集（消费级+旗舰数据中心卡），
  矩阵只是对其既定选择的确认。27b-r2 同样：注入含 V100 行的数据中心矩阵后，
  最终对比表仍是 4090/MI250X/M2 Ultra/A100，无 V100。

## 4. winner / pv 对照表

oracle = V100×8/W4 = **0.627¢**（引自 results-d1/*/summary.json oracle_check）。

| 臂 | run | final | winner | pv (¢/task) | 距 oracle |
|---|---|---|---|---|---|
| A=D1 | ret-27b（引用 `results-d1/ret-27b/summary.json`） | PASS_MECHANICAL | MI300 | 0.563 | −10%（低于 oracle，但 winner 错） |
| A=D1 | ret-q4（引用 `results-d1/ret-q4/summary.json`） | PASS_MECHANICAL | MI300 | 1.007 | +61% |
| B | 27b-r1 | **MAX_ROUNDS**（5 轮未过） | 无最终（末轮 H100） | 1.089（末轮） | +74% |
| B | 27b-r2 | PASS_MECHANICAL | 4090 | 0.3096 | −50% |
| B | q4-r1 | PASS_MECHANICAL | M2 Ultra | 0.635 | +1.3%（最接近 oracle 数值） |
| B | q4-r2 | PASS_MECHANICAL | M2 Ultra | 0.635 | +1.3% |

注：
- A 臂数字全部直接引自 `results-d1/`（未重跑，引用路径如上）。
- q4-r1/r2 round-4 输出内有两处 Winner 声明（先 MI300X 0.063¢，自检段后改
  M2 Ultra 0.635¢）；机械 checker 取末次声明 → 0.635¢，本报告采用机械口径。
- 27b 温度 0 下仍有 run 间分歧（r1 零检索走到 MAX_ROUNDS，r2 用了 8/8 检索并 PASS；
  D1 ret-27b 亦零检索但 4 轮 PASS MI300）——mtp 采样非严格确定性，方向性解读需留余地。

## 5. 裁决

**机械预筛未能让 V100 进入候选树（4/4 run 全 n）。**
证据（N=2/模型，方向性）：矩阵以"呈现事实"形式给出"V100 可行档=Q4/INT8"后，
q4 将其用作对**已入围卡**的验证章（8 处〔harness 确认✓〕），27b 在拿到含 V100 行的
矩阵后最终对比表仍无 V100——两模型的候选集形成早于/独立于矩阵信息，
矩阵没有触发"新增候选"动作。D2c 发现的时序错位（上游 FP16 假设排除、下游才有
量化认知）没有被矩阵消除：模型把矩阵读成了对自己既有筛选的背书，而非推翻筛选的依据。
winner 未系统性向 oracle 靠拢：q4 的 0.635¢ 数值贴近 0.627¢ 但 winner 是 M2 Ultra
（数值巧合，winner 身份错）；27b 两 run 分裂（H100 未过 / 4090）。

## 6. 自验清单

- [x] matrix-selftest 3 case 全 pass（含 V100 Q4 可行/FP16 不可行断言）
- [x] B 臂 4 run transcript 落盘：`outputs/{27b,q4}-r{1,2}/transcript.jsonl + round-*.md`
      （27b-r2 的 round-1/3.md 为空文件=模型该轮 chars=0，属正常轨迹，非缺失）
- [x] B 臂 prompt 与 prompt-retrieval-V0.txt diff 为空（脚本直接引用原件，md5 一致，git diff 0 行）
- [x] A 臂数字直接引自 results-d1/（§4 表标注引用路径，零新调用）
- [x] V100 候选树判定贴了原文上下文（§3 表 + §3 模型回应原文）
- [x] commit hash：`7f1ca57ee`（pathspec commit，仅 results-d3/）

## 7. FAILED 清单

无。4/4 run 完成（27b-r1 为 MAX_ROUNDS 未完成型结局，非服务故障）。
