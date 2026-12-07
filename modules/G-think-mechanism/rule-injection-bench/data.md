# origin: ai · 2026-12-08 · 五段注册
# data — rule-injection-bench（物理位置登记；脚本/历史引用硬编码，登记代替搬迁）

## 原位数据（不搬）

| 位置 | 内容 | 规模/状态 |
|---|---|---|
| `experiments/rule-injection-bench/` | 实验原位：runner.py + tasks/（5 任务题面）+ results/（38 个 per-run json + scores.json） | 小（<1M），2026-11-19 单晚跑完 |
| `experiments/rule-injection-bench/results/A*_T*_r*.json` | 38 个 per-run 落盘（A0 n=8 / A1 n=15 / A2 n=15；A0 缺 T4/T5 各 rep、A1 缺 T2 一 rep——非均衡） | 只读 |
| `experiments/rule-injection-bench/results/scores.json` | 汇总文件，**仅 3 行（A2_T5 r1-r3），陈旧**，不代表全量 | 失效汇总 |
| `experiments/rule-injection-bench/runner.py` | 实验脚本（路径/模型硬编码 :8787） | 代码原位 |

## 不搬的原因

- runner.py 与历史引用硬编码 `experiments/rule-injection-bench/` 原位；
- 数据总量小但引用面窄（仅 experiments/INDEX.md 一处索引），搬迁收益≈0。

## 2026-12-08 复算（本单元注册时从 38 个 per-run 文件重算，替代陈旧的 scores.json）

| 臂 | n | 均分 |
|---|---|---|
| A0（无注入） | 8 | 6.62 |
| A1（短注入） | 15 | 7.93 |
| A2（长注入） | 15 | 6.60 |

per 臂×任务（n=2-3）：A0/T1 4.00 · A0/T2 7.00 · A0/T3 10.00(n=2) · A1/T1 6.00 · A1/T2 7.00 · A1/T3 10.00 · A1/T4 10.00 · A1/T5 6.67 · A2/T1 6.00 · A2/T2 7.00 · A2/T3 10.00 · A2/T4 3.33 · A2/T5 6.67。
零分 run（疑似退化）：A1_T5_r3 / A2_T4_r1 / A2_T4_r3 / A2_T5_r2。
注：n 太小（每格 2-3），以上仅为描述性读数，不构成统计结论。
