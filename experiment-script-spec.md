# origin: ai · 2026-12-15 · 实验脚本统一规范（forward-only 契约）

D 指令："以后实验脚本能不能做统一一点，生成和存放目录都按照不同设计/变量，声明好再循环遍历。"
D 补充（12-15）："这套分类是层层嵌套的，因为从大到小包含"——本规范不是平行于五段规格的独立契约，而是**五段规格在 data 段内的下一层**，必须锚定在单元内，不游离。
本规范 = 新实验的强制格式；存量实验不追溯改造（已按家族/兼容层归位，见 stage-ablation/DATA-INVENTORY.md 2026-12-15 节）。

## 嵌套链（从大到小，每层包含下一层）

```
workspace
└─ 仓 (pfb / decomp / …)
   └─ module <M>/                      # = 一个主猜想（五段，sop/research-unit-spec.md 12-15）
      └─ unit <unit>/                  # 研究单元 = 五段规格（sop/research-unit-spec.md）
         ├─ idea.md                    # ① 猜想
         ├─ research/                  # ② 调研
         ├─ design.md                  # ③ 实验设计
         ├─ data/                      # ④ 实验产物
         │  └─ <exp-id>/               #    单次实验 = 本规范（④ 内的下一层）
         │     ├─ manifest.json        #    声明先行：跑之前写
         │     ├─ scripts/             #    执行脚本（run.py 按 manifest grid 遍历）
         │     ├─ result/ (+logs/)     #    机器产物 + 日志
         │     └─ analysis/            #    单实验小结（md）
         └─ report.md                  # ⑤ 分析报告（结论指向 data/<exp-id>/result/*.json）
```

- **实验根 = `unit/data/`**：`exp-scaffold.sh <exp-id> <unit>/data` 生成。实验不游离在 module 顶层或仓顶层（stage-ablation 顶层 62 脚本是存量特例，hook R3 已封平铺区，新实验不得再落那里）。
- **段间引用（承接五段 rule 2）**：report.md 的结论必须指向 `data/<exp-id>/result/*.json` 具体文件；design.md 声明本单元要跑哪些 exp-id（实验清单）。
- **跨实验共享 harness**（如 s5_state_machine.py）留 module 顶层 scripts/，实验目录内脚本 import 不复制——共享层不属于任何单个实验，是 module 级资产。

## manifest.json 契约（声明先行 = 本规范的核心）

```json
{
  "exp_id": "s5-sm-q6-r1",
  "created": "2026-12-15",
  "purpose": "一句话：本实验验证什么",
  "variables": {
    "arm": ["s5", "cot"],
    "question": ["q6"],
    "round": [1]
  },
  "fixed": {"model": "qwen3.8-27b-mtp", "temp": 0.0, "max_tokens": 32000},
  "judge": {
    "type": "mechanical_gt | same_family_relative | cross_family_absolute",
    "detail": "机械GT: 判据是什么(可执行代码/精确匹配/公式symcheck); 同族相对: 哪个模型判哪个模型, 只主张A>B不主张绝对值; 跨族绝对: ≥3独立家族+kappa≥0.7",
    "claim_strength": "absolute | relative_only"
  },
  "grid": "variables 的笛卡尔积 = 本次要跑的全部格子",
  "output_pattern": "result/{arm}-{qid}-r{round}.json",
  "entrypoint": "scripts/run.py",
  "status": "declared | running | done | aborted"
}
```

**规则：**
1. **先写 manifest 再跑**：`variables` 的笛卡尔积就是循环空间，脚本按 grid 遍历，不允许脚本里硬编码"跑这几个"。
2. **产物命名 = output_pattern**：文件名本身携带变量值（臂-题-轮次），不依赖脚本才知道这是什么。
3. **fixed 与 variables 分离**：不变的写 fixed，变的写 variables——"哪些是控制变量"一眼可见，这就是 D 要的"按不同设计/变量区分"。
4. **status 流转**：declared→running→done/aborted。aborted 必须写 reason 字段。
5. **一个实验一个目录**：不同变量组合 = 不同 exp-id 目录，不往同一目录塞第二套变量。
6. **judge 契约（结论强度不能超过 judge 可靠度）**：
   - `mechanical_gt`（可执行代码/精确匹配/公式 symcheck）→ 不依赖 LLM judge，可主张绝对数字，`claim_strength: absolute`
   - `same_family_relative`（27b 判 27b，臂 A vs 臂 B）→ 只主张相对（A>B），报告必须标"仅相对有效"，`claim_strength: relative_only`
   - `cross_family_absolute`（≥3 独立家族 + kappa≥0.7）→ 可主张绝对数字，但当前外部通道离线时**不可达**
   - **硬规则**：要绝对数字但没有跨族通道 = 这个实验不该立项（拦在 manifest 阶段，不是跑完再说）。report.md 必须有一行"judge 一致性检查"：本实验 claim_strength 与 judge.type 是否一致。

## 生成方式

- 新实验由 `scripts/exp-scaffold.sh <exp-id> <root>` 生成骨架（manifest 模板 + 四层空目录 + run.py 桩）。
- scripts/run.py 从 manifest 读 grid，循环遍历，每格落一个 result 文件——脚本不含实验逻辑之外的硬编码。

## 适用范围（什么算"实验脚本"，什么不算）

**必须走本契约**：跑变量组合、产生可对比结果的脚本（臂×题×轮次这类 grid 遍历）。
**不走本契约**：
- 共享 harness（judge/runner/解析器）：归模块级 `scripts/`，被实验脚本 import，不复制；
- 一次性探针/诊断脚本：用完即弃，不落实验目录；
- 纯分析脚本（消费已有 run 产物，不再跑模型）：归 `analysis/`，不建 manifest。
判据一句话：**这个脚本会不会产生新的、带变量标签的结果文件？** 会→走契约；不会→不走。

## 保证机制（怎么保证新实验走契约，不是文档承诺）

1. **PreToolUse hook**（`~/.hermes/agent-hooks/file-placement-gate.py` R5）：
   新建 .py 时**从文件所在目录向上找** `manifest.json`（run.py 在 `<exp>/scripts/` 下，
   manifest 在 `<exp>/` 根；run.py 在 `<exp>/scripts/` 下)——找不到则平铺区（stage-ablation 根）直接**拦**，其他位置
   **警告**指路 scaffold。hook 在文件落盘前生效。顶层 .py 归 R2 拦，R5 不管。
2. **存量豁免**：已存在的 .py 修改不拦（只拦新建），存量脚本不追溯改造。
3. **共享 harness 豁免**：`pfb/scripts/` 放了 `manifest.json`（kind=shared-harness）声明身份，
   hook 放行；其他 harness 目录同理——放一个 kind 声明文件即可。
4. **fail-open**：hook 自身异常=放行（继承设计纪律），门禁坏了不卡死工作流——
   所以 R5 是"提高违规成本"不是"绝对保证"，配合第 5 条兜底。
5. **提交时自查**：commit 前 `git status --porcelain | grep '\.py$'` 扫新增脚本，
   逐个确认父目录有 manifest.json（或属豁免类）。hook 拦"写文件"时刻，这条拦"提交"时刻，
   两层独立。

## 产物存放规则（在哪 + 叫什么名）

**在哪**：实验根 = `unit/data/`（五段④ 的 data 段）。stage-ablation 这个单元的 data 段
= `experiments/stage-ablation/data/`，所以实验落 `experiments/stage-ablation/data/<exp-id>/`。
**不许游离在仓顶层或 experiments/ 顶层**——游离=没有单元归属=下次没人知道它属于哪个研究。
（scaffold 的 root 参数就传这个 data 段路径。）

**叫什么名**：
- 实验目录 = exp-id，格式 `{臂族}-{主题}-{版本}`（如 spec-demo-v1、s5-sm-q6-r1）；
- result 文件 = manifest.output_pattern，变量值直接进文件名（`{arm}-{qid}-r{round}.json`）
  ——文件名自描述，不打开文件、不看脚本就知道这是哪格的结果；
- 日志 = `result/logs/`，与 json 同 exp-id 前缀；
- 单实验小结 = `analysis/summary.md`（一个实验一个，跨实验汇总归单元 report.md）。

**谁强制**：hook R3 拦 stage-ablation 平铺区新建（产物落错地方直接拒）；R5 拦无 manifest
的 .py。落点规则 + 命名规则两层：落点靠 hook，命名靠 manifest.output_pattern 声明。

## 拦截（历史）

- `~/.hermes/agent-hooks/file-placement-gate.py` R3 已拦 stage-ablation 平铺区新建；本规范是其正向指引（hook 指路的"规范落点"即本契约）。R5（12-15 增）把本契约从"正向指引"升级为"机械检查"，见上节。
