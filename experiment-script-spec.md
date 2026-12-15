# origin: ai · 2026-12-15 · 实验脚本统一规范（forward-only 契约）

D 指令："以后实验脚本能不能做统一一点，生成和存放目录都按照不同设计/变量，声明好再循环遍历。"
本规范 = 新实验的强制格式；存量实验不追溯改造（已按家族/兼容层归位，见 stage-ablation/DATA-INVENTORY.md 2026-12-15 节）。

## 目录契约（每个实验一个自包含目录）

```
<experiment-root>/<exp-id>/          # exp-id = 臂-题-版本，如 s5-sm-q6-r1
├── manifest.json                    # ① 声明先行：跑之前写，不是跑完补
├── design/                          # ② 脚本（本实验专属）
│   ├── run.py                       # 主脚本，单一职责
│   └── judge.py                     # 判分（如有）
├── result/                          # ③ 机器产物（json/jsonl）
│   └── <arm>-<qid>-r<N>.json
├── result/logs/                     # ④ 日志
└── analysis/                        # ⑤ 结论文档（md）
```

- 跨实验共享的 harness 留原处（如 stage-ablation 顶层 s5_state_machine.py / ablation_harness.py），实验目录内脚本 import 它们，**不复制**。
- 与 `research-unit-spec.md` 五段的关系：五段是研究单元粒度（idea/research/design/data/report）；本规范是**单次实验**粒度，落在五段的 data/ 段内。两者正交，不冲突。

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
