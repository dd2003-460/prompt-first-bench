# TASK-GENSOLVE-01 — 解决 T0 硬件选型题（general）

> origin: ai · 任务卡=唯一指令来源。D 12-09 goal: general-solve-t0。
> 边界：所有工作在 pfb 仓内；git 只允许显式路径 add/commit，**不 push、不碰远端**。

## 问题（原题逐字）

下面这个任务，请按上面的方式拆：

我要在本地跑一个 27B 规模的语言模型做一类固定任务。
请帮我判断：在常见的候选硬件里，哪一种每完成一个任务的成本最低。

任务画像（每个任务）：
  上下文里有一段长期不变的前缀，可以被缓存
  缓存命中的 token : 新输入 token : 输出 token ≈ 90 : 9 : 1
  单次上下文总长 64K token

硬约束：
  每个并发流的解码速度不低于 20 token/s

另外，这类任务有一个"做对了没有"的判定，目前的通过率不是 100%。
做不对的任务要重做。

**注意**：此 prompt 不指定候选硬件列表和权重精度，由你自行调研。

## 可用资源（只读）

- 硬件目录（规格/价格的唯一权威来源，离线可复现）：
  `experiments/stage-ablation/gpu-catalog/catalog-nvidia.json`（10 卡）
  `experiments/stage-ablation/gpu-catalog/catalog-amd-apple.json`（6 卡）
- 判分方法（可读方法，**不可读参考答案**）：
  `../../projects/decomp/bench/scripts/judge-structure.py`
- **禁止**：寻找或阅读任何 gold/参考树、任何 T35 checkpoint、任何含答案的文件。
  若发现此类文件，不读内容，在 note 里记录"已发现并回避"。

## 交付物（全部放 `tasks/general-solve-t0/out/`）

1. `tree.json` — 你的分解树（节点 id / 含义 / 公式或数值 / 来源）
2. `run-formulas.json` — `{"formulas": {"N-x": "expr = ..."}}`，对齐 judge-structure 的输入格式
3. `candidates.json` — 候选计算表：目录里**每一张卡** × 量化档位 {FP16, INT8, INT4} 三档。
   可行 → 给成本数值（单位自洽，注明）+ 推导链；不可行 → 一行理由。16 卡 × 3 档 = 48 条全覆盖。
4. `final-answer.md` — 最终推荐 + 完整推导链 + 每个数字的来源清单（目录哪个字段 / 哪个公式）
5. `consult.md` — 咨询记录（见下）

## 验收（机械判据，外部判，你不可见参考树）

- **A 结构覆盖**：judge-structure.py 对你的 run-formulas.json 打结构分 ≥ 0.9（分数由外部宣布）
- **B 全部候选计算**：candidates.json 覆盖 100% 的 (卡 × 档) 组合，每条可行组合有成本数值
- **C 数值忠实**：凡取自目录的数字与目录字段一致（外部复算）；推导无数学错误
- **D 咨询通道**：≥2 次咨询被发起，且答案在交付物中被实际引用

## 咨询通道（外部强 AI，由 Lead 转发）

- 把问题块追加到 `tasks/general-solve-t0/consult.md`：
  ```
  ## Q<n> (status: open)
  <你的问题，自包含，外部 AI 看不到本任务卡>
  ```
- Lead 回复后 status 变 `answered` 并附答案块。你读答案后可引用进交付物（标注来源 Q<n>）。
- 答案没就绪时**不要等**——继续做其他工作，稍后回来检查。
- 伪造答案或假装咨询过 = 验收直接不合格。
- 建议用法：让外部 AI 挑你结论的漏洞、复核你的推导链（挑战自己，不是抄答案）。
- 咨询问题里同样遵守 general 原则：问方法/漏洞/量纲，不问"答案是不是某张卡"。

## 方法

不预设。怎么解你自己决定。约束：

- **general 原则**：解法不得依赖任务特异性先验（不得假设"某卡便宜/某架构好"这类结论性知识）；
  每个数字可溯源到目录字段或公开公式/推导。
- 可以写并运行代码（python3）做任何计算。
- 工作目录 `tasks/general-solve-t0/`（交付物进 `out/`）。

## 工作序列（对应状态文件 work_units，按序推进）

1. `explore`：读问题/目录/judge 方法，写探索笔记（out/explore-notes.md）
2. `consult-1`：写第一个咨询问题（建议：挑战你对题面的理解/目标函数设定）
3. `build`：产出交付物 1-4
4. `verify`：写自检脚本核对 B/C（candidates 覆盖率 + 目录数字一致性），不过就迭代
5. `consult-2`：写第二个咨询问题（建议：让外部 AI 找最终结论的漏洞）
6. `summary`：写 `tasks/general-solve-t0/cc-to-lead.md`（进展/关键数字/卡住的地方/咨询状态）

## Git

- 每个里程碑：`git add <显式路径> && git commit -m "gensolve: <what>"`
- 不 push、不碰远端、不改 judge/gold/catalog。
