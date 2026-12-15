# origin: ai
# q-battery-gold-match 单元 · data（原位登记，不搬迁）

## 结果产物（module 级 research/ 原位）
| 文件 | 角色 |
|---|---|
| `research/q-battery-gold-match-20261201.md` | 三题 gold 匹配主报告（分数+两个系统性发现+27b 能力画像） |
| `research/q3-gold-match-20261201.md` | Q3 单题探针详情（9/17 覆盖、漏 7 叶子清单） |
| `research/results/q3-gold-match-result.json` | Q3 机器可读结果（note: 报告提及的 q2/q4-*-result.json 未在本 module 找到，疑在原位未落盘或在 lg-pilot-p2/output/，[待核验]） |

## gold 题面（experiments/ 原位，顶层禁区，只引用不移动）
| 文件 | 角色 |
|---|---|
| `experiments/stage-ablation/gold/Q2.md` / `Q4.md` | Q2/Q4 gold 节点树 |
| ~~`experiments/stage-ablation/gold/Q3.md`~~ | ⚠️ 2026-12-08 核查：该路径已不存在（gold/ 现存 Q1/Q2/Q4/Q5/Q9/S5 九件）；q3-gold-match 报告引用的是 2026-12-01 时的 25 节点 Q3 gold。去向未查明，列入 _shared-data.md |

## 仪器/脚本（原位）
| 文件 | 角色 |
|---|---|
| `lg-pilot-p2/retrieve.py` | 确定性 rg 检索节点（防作弊排除 gold/venv/eval） |
| `lg-pilot-p2/gold-scorer.py` | gold 关键词判分器（⚠️ 奖励啰嗦伪影，见 bare-vs-graph 红队自检） |
| `lg-pilot-p2/bare-baseline.py` | 无图基线（同题面同模型自由作答） |

## 核验回执（原位）
`research/q3-slo-validity-20261201.md`（SLO 合理性）/ `research/q3v3-n7-spec-verify-20261201.md`（3090 规格双源）/
`research/web-llm-selfref-debias-20261201.md`（自指环去偏）/ `research/wbs-atomicity-check-20261201.md`（分解深度判据）
