# TASK-RBE-D2a — checker winner 解析口径修复（rework-t0）

> origin: ai · 2026-12-09 · 唯一指令来源=本文件。红线：不碰 harness/prompt/checker 的**行为**
> （winner 解析是判分口径 bug，修它属于修尺子，允许；但修完必须回归证明其余三臂不变）。
> 不碰 8000/8787 服务。git 只 add 自己的显式路径。

## 背景（一手事实，已核验）

- 目录：`/Users/a1-6/Desktop/workspace/pfb/experiments/stage-ablation/rework-t0/`
- `results-d1/` 下 4 个 run 目录（fam-27b / fam-q4 / ret-27b / ret-q4），各有
  `summary.json` + `transcript.jsonl` + `round-{1..n}.md`。
- 症状：ret-q4 的 `summary.json` 里 `oracle_check.winner_declared="MI300"`、
  `point_value_cent=1.007`，但其最终答案 `ret-q4/round-5.md` 正文实际论证
  winner=A100 Q4（N=1/N=2 表、敏感性分析全围绕 A100）；1.007 恰好等于正文
  "次优选择"表里 L40S 那行的 ¢/task(N=1) 值。→ winner 抽取规则与模型输出结构错位。
- 其余三臂 winner/pv 与正文一致（fam-27b=A100/0.32, fam-q4=MI300/0.93,
  ret-27b=MI300/0.563），**不许被你的修改改变**。

## 任务

1. **定位**：winner_declared / point_value_cent 是在哪里解析出来的
   （`rework_probe_retrieval.py` 和/或 `checker_v2.py`，grep `winner_declared`、
   `point_value`）。读懂它的抽取规则（正则？取最后一张表？取"最终选择"字样附近？）。
2. **诊断**：用 ret-q4/round-5.md 实际文本走一遍该规则，写出"规则在这份文本上
   具体取到了哪一行/哪个 token"的诊断记录（3-10 行即可）。
3. **修复**：改解析规则使其对 ret-q4 取到 A100 Q4 及对应 pv。
   原则：规则要 general（不能给 ret-q4 写特判），基于"模型显式声明最终选择的
   位置"而不是"表里某行"。
4. **重判**：写独立脚本 `rejudge-d1.py`（不重跑模型，只重新解析 4 个 run 的
   round-{n}.md + 现有 summary.json，产出 `results-d1/rejudged.json`，每 run 一条：
   winner_declared / point_value_cent / 与旧值的 diff）。
5. **回归**：rejudged.json 中 fam-27b / fam-q4 / ret-27b 三臂的 winner 必须与
   旧值一致（pv 允许 ±0.01 浮点差）；不一致=修复引入回归，回滚修复并报告。
6. **更新** `results-d1/results-d1.md`：主表 winner/pv 两列换成 rejudged 值，
   数据质量节第 1 条改为"已修复（commit X）+ 修复前后对照"。
7. **commit**：用 pathspec 形式 `git commit -m "rework-t0: D2a checker winner 解析修复 + rejudge-d1" -- <你动过的文件逐个列出>`
   （同仓另有 sub 在并发提交，pathspec commit 只提交指定路径，不会卷入别人的暂存文件；
   禁止裸 `git add` + 裸 `git commit`）。

## 自验（报告前全过）

- [ ] rejudge-d1.py 可重复跑（跑两遍输出相同）
- [ ] 三臂回归一致（列出证据：旧值 vs 新值）
- [ ] ret-q4 新 winner 与 round-5.md 正文人工核对一致（贴出正文里你依据的那 2-3 行）
- [ ] commit hash

## 报告格式

```json
{
  "bug_location": "文件:行号 + 原规则一句话",
  "diagnosis": "规则在 ret-q4 上取到了什么",
  "fix_rule": "新规则一句话",
  "rejudged": {"fam-27b": "...", "fam-q4": "...", "ret-27b": "...", "ret-q4": "旧MI300/1.007→新X/Y"},
  "regression_ok": true,
  "commit_hash": "..."
}
```

## 预算纪律

- 增量写：先诊断落盘 → 再修 → 再 rejudge，每步完事就 commit 一次（可以多个小 commit）。
- 输出预算紧张时先保证诊断+rejudge 落盘，修复可留半成品+TODO。
- 不要重跑任何模型 run。不要改 prompt/harness 的 QUERY 协议部分。
