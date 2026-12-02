# T5 回执：Goal Contract 变更接受判据（schema + 回归检查薄封装）

日期：2026-12-03 · 载体：sub-27b · 唯一指令来源：scratch/t5-contract-taskcard.md

## 产出

| 文件 | 说明 |
|---|---|
| `contract-schema.json` | 三件套 schema（frozen_invariants / change_acceptance / directive_source+consumers），JSON 合法（python json.load 通过） |
| `contract_regression_check.py` | 薄封装 126 行（≤150 达标），复用 judge_drift_probe.py，无 LLM/网络 import（argparse/json/os/subprocess/sys 全 stdlib） |
| 本回执 | 自测输出 + 消费方核验结论 |

## schema 内容摘要

**frozen_invariants（4 条，全部形式化已有不变量，逐条标来源，未新造规则）**
- FI-1 红线文件 AGENTS.md 非临时内容不可修改 ← AGENTS.md 文件首行
- FI-2 校准集锚点只增不删（扩充经锚点移除检验）+ 基线按 prompt sha 版本化（rubric 改版=新基线非报警）← decomposition.md T6 行 + T2 行
- FI-3 git add 只加指定文件，绝不 git add -A ← T5 任务卡（形式化本 worktree 已执行的 git 纪律）
- FI-4 校准集冻结输入 sha256 指纹不可篡改，指纹不符即中止 ← calibration-baseline.md L73 + judge_drift_probe.py verify_frozen()

**change_acceptance**：method=paired_comparison+regression；regression_executor=judge_drift_probe.py；reject_criteria=「校准集重判 Hamming > 阈值 或 θ CI 下界跌破基线 θ 锚定值」（卡原文）；paired_comparison=「改动前后同输入对比产出」（卡原文）。rationale：纯审批=合规仪式≠检验（T5 行 ③）。

**directive_source**：三档 enum 逐字照 decomposition.md T5 行 ④ 原文（d_goal/d_action/lead_derived），watchdog_stop_order_effect 逐档说明效力（①②层 D 指令>军师判断、Lead 可自裁否决；③层决策权在 Lead + 两条硬约束：诚实标注 + 军师质疑时重审推导链），未自创第四档、未改效力关系。

**consumers**：advisor=`persona-advisor/standing-directives.md`；lead=`decomposition.md 任务表 directive_source 列`。

## 脚本自测（两组，假 verdicts 构造于 scratch/，不落 worktree）

**组 1：一致 → exit 0**（before=after，12 锚点 C1-C12 相同）
```
$ python3 contract_regression_check.py --before t5_before.json --after t5_after_same.json
[contract-check] mode=paired compared=12 flips=0 degraded=0
[contract-check] ACCEPT (exit 0): 翻转数未超阈值且无方向性退化
EXIT=0
```

**组 2：翻转 4 条 → exit 1**（after 翻转 C1/C3/C5/C7）
```
$ python3 contract_regression_check.py --before t5_before.json --after t5_after_flip4.json
[contract-check] mode=paired compared=12 flips=4 degraded=4
[contract-check] REJECT (exit 1) 拒收理由:
  - 翻转数 4 > 阈值 3: C1, C3, C5, C7
  - 方向性退化 agree→disagree: C1, C3, C5, C7
EXIT=1
```

**探针模式冒烟（只 --before）**：透传探针 exit 码——实跑 judge_drift_probe.py --probe（20 锚点 132s，status=no-alert，hamming_vs_baseline=1<3，θ=0.16 CI[0,0.9546]）→ 探针 exit 0 → 本脚本 exit 0。报警时（探针 exit 2）本脚本 exit 1 的映射在代码内（run_probe_mode），本次实跑落在 no-alert 分支。
注：该冒烟按探针自身行为向 drift-history.json 追加了一条 probe 记录（探针正常状态文件，非本任务 commit 范围，未 add）。

## 消费方核验（只读，未改 persona-advisor）

**军师（advisor）链路**：`advisor_wake.py` 的 `standing_directives()`（L115-125）每轮读 `standing-directives.md` 全文，注入唤醒 prompt 的「【主人指令层 · D 近期 standing directives · 仲裁优先级最高】」段（L170）。该文件 §2 已在使用「指令来源=③Lead 推导层」标注（L9/L10）、§3 已在使用「停令效力随层级递减」判据（L17）——**directive_source 字段将来直接承载于此文件的每条活跃工作线条目，军师每轮必读，非死字段**。注入实现（字段格式化写入）不在本任务范围，由 Lead 后续做。

**Lead 链路**：decomposition.md 任务表（表头 L78：任务/依赖/读行/写行/commits/载体）加 directive_source 列即被 Lead 每轮读到——T5 行 ⑤ 要求「Lead 读它才知该不该自裁」，列即载体，无需额外链路。

## 验收自查

- [x] schema 三块齐全 + JSON 合法（json.load 通过，keys: kind/goal_id/version/created/note/frozen_invariants/change_acceptance/directive_source/consumers）
- [x] 脚本自测两组输出在回执（exit 0 + exit 1 各一）
- [x] 脚本不 import 任何 LLM/网络，纯本地（paired 模式纯字典操作；probe 模式 subprocess 调本地探针脚本）
- [x] 未改任何 goal JSON（~/.hermes/.stage-gate/ 未触碰）、未改 persona-advisor（只读核验）、未改 judge_drift_probe.py（只读复用）
- [x] commit 只含指定 3 文件（git add 逐文件，未 -A；persona-advisor 脏文件 + drift-history.json 探针追加均未 add）
- [x] 脚本 126 行 ≤150
