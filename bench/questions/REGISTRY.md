# origin: ai · 2026-12-10 · 题面统一编号注册表（D 指令: 此后本仓库一律统一）

核心题 = **q0**（D 统称 **T0**）：27B 模型本地部署硬件系统，最大性价比。
正典题面 = `bench/questions/q0-deploy-27b.txt`（唯一版本，不指定硬件候选——搜索能力是考题本体）。

## 活跃编号

| 编号 | 文件 | 域 | 原名 |
|------|------|----|------|
| q0 | q0-deploy-27b.txt | 核心 T0 | oood-probe/q-t0.txt |
| q1 | q1-longevity.txt | 个人 | personal-01-longevity.txt |
| q2 | q2-lipstick.txt | 个人 | personal-02-lipstick.txt |
| q3 | q3-car.txt | 个人 | personal-03-car.txt |
| q4 | q4-house.txt | 个人 | personal-04-house.txt |
| q5 | q5-outfit.txt | 个人 | personal-05-outfit.txt |
| q6 | q6-sneaker.txt | 个人 | personal-06-sneaker.txt |
| q7 | q7-laptop.txt | 个人 | personal-07-laptop.txt |
| q8 | q8-phone.txt | 个人 | personal-08-phone.txt |
| q9 | q9-gpu-h100.txt | 技术 | oood-probe/q-q1.txt |
| q10 | q10-network-arch.txt | 技术 | Q6-network-arch.txt |
| q11 | q11-storage-arch.txt | 技术 | Q7-storage-arch.txt |
| q12 | q12-eval-benchmark.txt | 技术 | Q8-eval-benchmark.txt |
| q13 | q13-vlm-arch.txt | 技术 | Q9-vlm-arch.txt |
| q14 | q14-rlhf-align.txt | 技术 | Q10-rlhf-align.txt |
| q15 | q15-nev.txt | 研究 | questions/q6-nev.txt |
| q16 | q16-rd.txt | 研究 | questions/q7-rd.txt |
| q17 | q17-nvda.txt | 研究 | questions/q8-nvda.txt |
| q19 | (stage-ablation) q19-disambig.txt | 实验 | l4-disambig-question.txt |
| q20-q28 | (stage-ablation) q20~q28-oood-*.txt | 实验 OOD | Q9-agi-pure ~ Q17-oood-trap-aluminum-clean |

## 规则

1. 新题从 q29 起递增，文件放 `bench/questions/`（实验题放 `experiments/stage-ablation/questions/`），本表登记。
2. 题面文件名 = `q<N>-<slug>.txt`，slug 小写连字符。
3. 引用题面一律用新编号路径；旧名（personal-0X / Q6-Q10 / q-t0 / q-q1 / Q9-agi~Q17-oood）只允许出现在历史叙述（runs/captures/archive/legacy）里。
4. 不规整题（指针文件、草稿、批文件）在 `experiments/stage-ablation/questions/legacy/`，不参与编号。

## 已知遗留

- `experiments/stage-ablation/questions/legacy/`：Q1-Q5 指针、Q9-agi-research 草稿、T53 批文件。
- decomp 仓 `bench/tasks/T0-local-27b/task.md` = 11-30 重建稿（⛔ 非正典），正典指针已改为 `pfb/bench/questions/q0-deploy-27b.txt`。
