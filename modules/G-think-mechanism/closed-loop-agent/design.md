# origin: ai · 2026-12-08 · 五段注册
# design — closed-loop-agent（控制变量矩阵 + 操作化）

## 分解矩阵（A/B/C 三条正交子线）

| 子线 | 子项 | 原子判据（机器可验） |
|---|---|---|
| A 缺口注册表 | A1 schema 设计（来源 run/节点/类型/状态/是否已 rework/lineage） | schema 过 python jsonschema 校验 |
| | A2 全局台账落盘（单文件 registry，>100 条时分片） | 回填 3 条历史缺口，grep 可查 |
| | A3 rework 前强制查台账（rework-gate.py） | 负例 exit 1 / 正例 exit 0 |
| B 记忆写入裁决 | B1 写入裁决协议（边界/输入输出格式/冲突消解/3 worked example） | 协议含 1 allow + 2 reject 示例 |
| | B2 裁决执行器 adjudicate.py（本地 27b @8787） | 3 worked example 跑通且与协议一致 |
| | B3 写入 lineage 日志 + 回放脚本 replay-lineage.py | 1 条真实写入回放输出非空引用链或显式「未被采纳」 |
| C 接线 | 台账/lineage 进 persona-advisor 指纹（事件驱动唤醒） | advisor_wake.py board_fingerprint 含 gap-registry + lineage 的 sha |

## 操作化

- 门禁脚本（registry/）：rework-gate.py（rework 前查台账）/ adjudicate.py（27b 裁决）/ replay-lineage.py（lineage 回放）/ register-from-receipt.py（回执→台账回填）；脚本用 HERE=Path(__file__).parent 相对寻址。
- 唤醒接线：modules/G-think-mechanism/persona-advisor/advisor_wake.py 的 board_fingerprint() = ACTIVE.md sha + 两仓 git HEAD + gap-registry.yaml sha + lineage.jsonl sha（2026-12-07 闭环接线）。
- 执行通道：cc ralph stage 模式（Stop hook 读 cc-state.json 的 stages/current_index，逐 stage 注入 stage-gate 门禁）；任务卡 = 唯一指令来源（cc 不漫游）。

## 边界（硬性）

- 仓内工作；git 只 add+commit，禁 push/禁碰远端；不碰 decomp 仓/~/.hermes/persona-advisor cron 配置。
