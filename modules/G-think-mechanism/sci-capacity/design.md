# design · sci-capacity
# origin: ai · 2026-12-08 补写（自 research/ 调研内嵌的实验安排节抽取）

## 实验安排（survey §实验安排，目录 pfb/experiments/stage-ablation/blackbox-elicit/）
| 实验 | 内容 | 状态（12-06） |
|---|---|---|
| E1 | l4-disambig 黑盒探针（有指令 vs 无指令，硬件域） | ✅ 完成（blackbox-probe.py, commit 74b932a43） |
| E2 | OOD 探针：soc 状态机树（283 节点，社科域）跑同一黑盒指令，测 P1/P2 | ✅ 完成（blackbox-probe-e2-soc.py） |
| E3 | 跨模型对照（更大模型无指令是否主动黑盒） | ⬜ 阻塞（本地无更大模型） |
| E4 | 消融：B 臂=全景+原因、无①②③④格式清单（动机 vs 格式正交性） | ✅ 完成（12-06） |
| T9 | rework 环：外部完备性反馈（点名漏网节点喂回 27b 补齐） | ✅ 完成（12-06） |

注：E2 原定载体 T5 报告树（文献调研域），实际改用 soc 状态机树——同为状态机产物、
域正交、节点 status 可直接机器对照，口径更干净。
判据口径：目标函数 = 完备性（外部遍历判）+ 区间有限（正则判）+ 最坏值闭合（重算存在性判）；
截止判定 = 外部图遍历（被 verified 节点引用却未列入黑盒表的 degraded/pending 节点存在 → rework），
不采模型自评"列完了"。
