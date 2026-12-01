# origin: ai · 2026-12-01 · Q3 域作废登记（D 指令：Q3 全部删掉，不修）

## 作废范围（本目录内）
| 类别 | 文件 | 状态 |
|---|---|---|
| 题面 | ../questions/Q3-v2-inference-infra-slo.md, Q3-inference-infra.md | DEPRECATED（题面-gold 粒度不对齐+域不匹配） |
| run 输出 | sm-q3v2-bare-r1..r5.json, sm-q3v2-graph01.json | DEPRECATED（题面作废连带） |
| 判分产物 | sm-q3v2-*-goldcov-v3*.json, sm-q3v2-*-pernode*.json | DEPRECATED（历史证据，不用于任何结论） |
| 专用脚本 | run_q3v2_bare.py, score_q3_*.py, run_q3_*.py | DEPRECATED（Q3 专用） |
| 通用仪器 | score_per_node_judge.py, aggregate-n5-hitrates-v2.py | **VALID（不随 Q3 作废，见 INSTRUMENTS.md）** |

## 根因（为什么删不修）
题面="选框架"（GPU 固定，变量是软件）vs gold 树半数节点=硬件物理量（Roofline/TC/NVLink）。
正交性违规（N-1×N-7 共享 TPOT）和粒度不对齐（题面要求分解、gold 要求定量建模）
都是域不匹配的表层症状。修一层暴露上一层假设错 → 不可修，全删。
gold 树归档：projects/decomp/bench/archive/gold-inference-infra-domain-mismatch-20261201/

## 教训（登记进自问清单/台账）
题面要求 ↔ gold 标准 ↔ 判官判据 三层必须对齐，且域必须匹配（变量轴一致）。
