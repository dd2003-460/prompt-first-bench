# report · autonomous-reliability
# origin: ai · 2026-12-08 补写（结论摘自 data/ 各回执，未新增实验）

## 回路状态（基础设施三件套，截至 2026-12-03）
| 组件 | 状态 | 证据 |
|---|---|---|
| θ 激活（judge 校准集） | 就位 | data/calibration-baseline.md + drift-probe-receipt-v4.md（v6 判分产物 209 hit 全量机械核验） |
| 漂移报警（T2b） | 就位 | data/drift-probe-receipt{,-v2,-v3,-v4}.md（Lee-Lab 诊断试验校正层，逐字公式升级至 v4） |
| Goal Contract（T5） | 就位 | data/t5-contract-receipt.md（schema + 126 行回归检查薄封装，自测过） |

## 关键判决
- **judge 机械层：过（有条件）**（data/mechanical-baseline.md）：面对已知真值判得对
  （10/10 合成探针全对，FP=FN=0），重判零漂移（5/5 一致）；25/44 节点处中间态（不稳定区，
  校准集要攻的目标）；185 条"reason 只引节点 id 不引概念"的薄证据判定 = 证据质量问题，
  机械层无法判，列"需人判"清单。
- **外部交叉验证**（data/external-crossval-agent-reliability-20261202.md，ChatGPT）：
  Hamming 距离不能是唯一漂移指标——只测"行为变了"不测"变差了"；需三独立监控量
  （Hamming + FP/FN vs 已知标注 + Calibration Error）。
- **T16 已知弱点声明**（data/layer-coverage-receipt.md）：37 条关键词由 sub 人工提取未经 D 审，
  FP 清单即选词偏差的审计面。

## 置信度
- ⚠️ 全部基于同族 judge（qwen3.8-27b-mtp）自测 + 机械真值；异族通道（crossfamily-baseline.md）
  覆盖了 C1-C12 语义残余候选，但 arena 曾被 reCAPTCHA 拦截降级到 ChatGPT+Perplexity 双通道。
- 素材缺口：goal 层面（stage-gate 00-decomp 暂停态）的"剩余低优/待 D 裁"项
  （T4 混合判分门控 / T35-F 门禁可计算性 / T35-H gold 锚定）无本单元落盘判决，
  只在 stage-gate 状态里有记载。
