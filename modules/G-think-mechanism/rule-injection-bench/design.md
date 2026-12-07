# origin: ai · 2026-12-08 · 五段注册
# design — rule-injection-bench（控制变量矩阵 + 操作化）

## 控制变量矩阵

| 维度 | 取值 | 说明 |
|---|---|---|
| 臂（注入剂量） | A0 无注入（0 字符）/ A1 短注入（1040 字符）/ A2 长注入（23496 字符） | runner.py ARMS 字典；注入内容=规则文本 |
| 任务（规则类别） | T1 人话（plain-talk）/ T2 安全（safety）/ T3 调研（research）/ T4 来源溯源（source-trace）/ T5 自主性（autonomy） | tasks/t{1-5}-*.txt，每任务只考一类规则的遵从 |
| 模型 | qwen3.8-27B（本地 :8787，temperature 0.7） | runner.py LLM_MODEL |
| 重复 | 每臂每任务 r1-r3 | 计划 45 run |
| 评分 | judge=qwen3.8-27B（同族！），0-10 整数分 + judge_reason | runner.py judge_call；rubric 内嵌 |

## 操作化

- 跑：`experiments/rule-injection-bench/runner.py`（argparse：arms/n_runs/task_filter；llm_call → judge_call → 落 results/A{arm}_T{task}_r{rep}.json）。
- 汇总：`results/scores.json`（**陈旧**：仅 3 行，落后于 38 个 per-run 文件，见 data.md）。
- 每 run 落盘字段：run_id/arm/task/run/injection_chars/model_elapsed_s/response/response_chars/score/judge_reason/timestamp。

## 已知设计缺陷（反推自数据，conf 0.7）

- judge 与生成同族（27B 自评）→ self-preference 风险（对照：T38 fullloop 本地 27B judge 26/26 全 10/10 的自偏好实证）。
- temperature 0.7 且未见 per-rep seed 记录 → r1-r3 独立性弱于 seeded 设计。
- A1/A2 注入内容与 5 任务的对应关系未在文件中显式登记（哪个臂注入了哪几条规则需读注入源文件确认）。
