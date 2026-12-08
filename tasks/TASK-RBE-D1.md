# TASK-RBE-D1: 三臂对照真跑（families + retrieval × 27b + qwen4）

唯一指令来源=本文件。背景/设计见 `experiments/stage-ablation/rework-t0/design.md`（只读参考，不修改）。
bare 臂已有基线（design.md 表：27b=0.650¢, qwen4=0.9¢, V100 召回 0），**不重跑 bare**，只跑 families + retrieval 两臂。

## 跑 4 个 run（全用 rework_probe_retrieval.py，臂间差异只在 --prompt）

| run | 命令 |
|---|---|
| fam-27b | `python3 rework_probe_retrieval.py --base http://127.0.0.1:8787/v1 --model qwen3.8-27b-mtp --out results-d1/fam-27b --prompt prompt-families-V0.txt --max-retrievals 8` |
| ret-27b | 同上换 `--out results-d1/ret-27b --prompt prompt-retrieval-V0.txt` |
| fam-q4 | `--base http://127.0.0.1:8000/v1 --model Qwen4-35B-A3B-oQ4e-mtp --out results-d1/fam-q4 --prompt prompt-families-V0.txt --max-retrievals 8` |
| ret-q4 | 同上换 `--out results-d1/ret-q4 --prompt prompt-retrieval-V0.txt` |

cwd=`pfb/experiments/stage-ablation/rework-t0/`。同服务的两个 run 严格串行；27b(8787) 与 qwen4(8000) 是不同服务可并行。
每个 run 用 `nohup ... > results-d1/<name>.log 2>&1 &` 起，轮询 log 等 `FINAL=` 行；单 run 超时 40min 视为 hang，kill 后重跑 1 次，再 hang 如实报。

## 提取指标（写个小脚本 extract-d1.py，机械提取，不人工判读）

每个 run 从 `results-d1/<name>/summary.json` + transcript 末行提取：
- final / n_rounds / winner_declared / point_value_cent（oracle 0.627¢ 参照）
- **V100 召回**：最终答案文本中是否出现 V100（winner 或候选列表，grep 大小写不敏感）
- **族覆盖**：把最终答案文本喂 `checker_v2.py` 的 E1 函数，记 covered/5
- retrieval 臂额外：retrieval_budget.used、QUERY 触发次数（transcript retrieval_calls 长度）、是否 exhausted
- families 臂 sanity：retrieval_budget.used 必须=0（该 prompt 无 QUERY 协议），≠0 说明 harness 串了，如实报

## 产出

1. `results-d1/` 下 4 个 run 目录 + 4 个 .log
2. `results-d1/results-d1.md`：3 臂 × 2 模型表（bare 行从 design.md 抄），列=winner/point_value/V100召回/族覆盖/检索次数；末尾 3 行结论（retrieval 臂是否召回 V100、族覆盖是否优于 bare、families 臂是否已够）
3. `git add` 显式路径（results-d1/ 下全部 + extract-d1.py）commit，message 标 TASK-RBE-D1

## 红线

- 不改 rework_probe.py / rework_probe_retrieval.py / prompt 文件 / checker_v2.py（发现 bug 不修，如实报）
- 不动 8000/8787 服务配置
- 数字必须来自实际 run 输出，禁止估算/沿用旧值冒充
