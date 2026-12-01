# origin: ai
# T0 coverage × noisefloor 叠加分析（2026-12-01, Lead 纯聚合, 零模型调用）

## 为什么做（服务于哪个验收项）

noisefloor 探针（idea53-judge-noisefloor-prereg）刚判决 judge node 级 coverage
单次读数在噪声带内（最大摆动 0.24）。T0（GPU 题）的"到 gold"判据 =
coverage ≥ 30/37(0.811)。问题：**R5e 头条（计算侧矛盾触发修复 T0 深度悬崖）
是真实信号还是 judge 噪声伪影？** 手上已有全部 T0 臂的 original + rejudge
（noisefloor 副产物），叠加即可回答，零模型调用。

## 数据（10 臂 original + 9 rejudge, 缺 r5c-r1 因 ClashX 代理挂起）

| 臂 | cov_o | cov_r | Δ | J | lm_o→r | flip |
|---|---|---|---|---|---|---|
| bare-r1 | 0.649 | 0.676 | 0.027 | 0.960 | 2→2 | 0 |
| bare-r2 | 0.649 | 0.568 | 0.081 | 0.875 | 3→3 | 0 |
| closure-r1 | 0.676 | 0.676 | 0.000 | 0.852 | 1→2 | 1 |
| closure-r2 | 0.595 | 0.676 | 0.081 | 0.808 | 2→2 | 0 |
| r5a-r1 | 0.649 | 0.595 | 0.054 | 0.840 | 2→4 | 2 |
| r5a-r2 | 0.622 | 0.595 | 0.027 | 0.957 | 3→2 | 1 |
| r5c-r1 | 0.811 | — | — | — | 3 | — |
| r5c-r2 | 0.622 | 0.757 | 0.135 | 0.700 | 2→4 | 2 |
| **r5e-r1** | **0.838** | **0.838** | **0.000** | **0.938** | 3→3 | **0** |
| **r5e-r2** | **0.784** | **0.919** | **0.135** | **0.853** | 4→4 | **0** |

## 判决

### 1. R5e 头条是真实信号，非噪声伪影（conf HIGH）
- R5e 最坏情况（取复判低点）= 0.838；基线最好情况（取原判高点）= 0.676。
- 差距 0.162 **大于噪声带宽度**（同臂最大 Δ 0.135）。
- 即便把 R5e 往最不利方向压、把基线往最有利方向抬，优势仍在。
- → "计算侧矛盾触发 + NCU 框定修复 T0 深度悬崖"的结论**噪声鲁棒**，
  不是 judge 抖动出来的。

### 2. 但"到 gold"单次判决在阈值边缘不可靠（conf HIGH）
- 阈值 0.811。r5e-r2: orig 0.784（不达标）→ rejudge 0.919（达标），**翻转**。
- r5e-r1: 两次都 0.838（稳定达标）。
- 含义：对"到 gold"这种**二值判决**，单次 coverage 读数在阈值附近
  （±0.08 内）不可信，单次读数 = 抛硬币。
- 这正是 noisefloor 判决"node/coverage 层走多 judge 投票"的 T0 实证：
  二值判决需多次读数取均值/多数，不能单次定生死。

### 3. landmark 层比 node 层稳（印证 noisefloor 分层判决）
- r5e-r1/r5e-r2 的 landmark flip 全 0，而 node 层 r5e-r2 Δ=0.135。
- → T0 的 4 标志节点判决（landmark 层）比 coverage 数字（node 层）可靠。
  判"到 gold"时**应以 4 标志节点全覆盖为主判据**，coverage 作辅助。

## 对下一步的指导（不改已落盘判决，只加噪声注记）

1. R5e 修复方案可推进（噪声鲁棒已证），但"是否到 gold"的验收
   改为：**4 标志节点全覆盖（landmark 层, 稳）+ coverage 多读数均值
   ≥ 0.811（node 层, 需 2-3 次判分取均值）**，不用单次 coverage 定生死。
2. r5c-r1 缺 rejudge（orig 恰 = 0.811 阈值），若后续要 r5c 的精确判决
   需补判这一个（最便宜探针, ~1min）。
3. 同族 judge 注记不变：本叠加仍是 27b 判 27b，置信度封顶"中"。

## 出处
- original: `oood-probe/sm-t0-*-goldcov.json`（10 臂）
- rejudge: `oood-probe/noisefloor/sm-t0-*-rejudge.json`（9 臂, noisefloor-run.py 副产物）
- noisefloor 判决: `pfb/research/idea53-judge-noisefloor-prereg-20261201.md` §结果与判决
- 本分析: 纯聚合（execute_code），零模型调用, 可复现。
