# origin: ai · 2026-12-15 · 实验脚本统一规范（forward-only 契约）

D 指令："以后实验脚本能不能做统一一点，生成和存放目录都按照不同设计/变量，声明好再循环遍历。"
D 补充（12-15）："这套分类是层层嵌套的，因为从大到小包含"——本规范不是平行于五段规格的独立契约，而是**五段规格在 data 段内的下一层**，必须锚定在单元内，不游离。
本规范 = 新实验的强制格式；存量实验不追溯改造（已按家族/兼容层归位，见 stage-ablation/DATA-INVENTORY.md 2026-12-15 节）。

## 嵌套链（从大到小，每层包含下一层）

```
workspace
└─ 仓 (pfb / decomp / …)
   └─ module <M>/                      # 主题容器（pfb: modules/ ；decomp: bench/units/）
      └─ unit <unit>/                  # 研究单元 = 五段规格（sop/research-unit-spec.md）
         ├─ idea.md                    # ① 猜想
         ├─ research/                  # ② 调研
         ├─ design.md                  # ③ 实验设计
         ├─ data/                      # ④ 实验产物
         │  └─ <exp-id>/               # ⑤ 单次实验 = 本规范
         │     ├─ manifest.json        #    声明先行：跑之前写
         │     ├─ design/              #    脚本（run.py 按 manifest grid 遍历）
         │     ├─ result/ (+logs/)     #    机器产物 + 日志
         │     └─ analysis/            #    单实验小结（md）
         └─ report.md                  # ⑥ 分析报告（结论指向 data/<exp-id>/ 具体文件）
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
  "grid": "variables 的笛卡尔积 = 本次要跑的全部格子",
  "output_pattern": "result/{arm}-{qid}-r{round}.json",
  "entrypoint": "design/run.py",
  "status": "declared | running | done | aborted"
}
```

**规则：**
1. **先写 manifest 再跑**：`variables` 的笛卡尔积就是循环空间，脚本按 grid 遍历，不允许脚本里硬编码"跑这几个"。
2. **产物命名 = output_pattern**：文件名本身携带变量值（臂-题-轮次），不依赖脚本才知道这是什么。
3. **fixed 与 variables 分离**：不变的写 fixed，变的写 variables——"哪些是控制变量"一眼可见，这就是 D 要的"按不同设计/变量区分"。
4. **status 流转**：declared→running→done/aborted。aborted 必须写 reason 字段。
5. **一个实验一个目录**：不同变量组合 = 不同 exp-id 目录，不往同一目录塞第二套变量。

## 生成方式

- 新实验由 `scripts/exp-scaffold.sh <exp-id> <root>` 生成骨架（manifest 模板 + 四层空目录 + run.py 桩）。
- run.py 桩从 manifest 读 grid，循环遍历，每格落一个 result 文件——脚本不含实验逻辑之外的硬编码。

## 拦截

- `~/.hermes/agent-hooks/file-placement-gate.py` R3 已拦 stage-ablation 平铺区新建；本规范是其正向指引（hook 指路的"规范落点"即本契约）。
