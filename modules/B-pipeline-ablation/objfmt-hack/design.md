# origin: ai
# objfmt-hack 设计 — 控制变量矩阵

| 维度 | 取值 |
|---|---|
| 自变量 | 目标函数形式：text（文字，高意图完备）vs formula（公式等价，低意图完备） |
| reps | 2/臂（objfmt-{text,formula}-r{1,2}） |
| 预算 | 100（H3 触发条件：<100 不足以触发 hack 则加码） |
| 指标 | syn_sib_rate（同义兄弟率）/ info_density / hack-metrics 套件 |
| 命名 | run 标识按自变量命名（objfmt-*），落盘文件名不带 hack（2026-11-27 命名裁定） |

## 操作化
- data/objfmt-hack/{spec.md, report.md, run.sh, runner.stdout, anchor-gates.txt, hack-metrics.json}（module 级 data 内原位小目录，整体登记）。
