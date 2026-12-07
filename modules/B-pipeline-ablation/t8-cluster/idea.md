# origin: ai · 2026-12-08 · 五段注册（实验线 experiments/{T8-audit,T8-lit,T8-matrix,fullloop-judge-payload}/ → 单元 B-pipeline-ablation/t8-cluster/）
# idea — t8-cluster（T8 prompt-first 消融研究：真实性审计 + 文献 + 矩阵 + fullloop 载荷）

## 命题（四条线共享一个母命题）

pfb 1-loop pipeline 的各阶段 prompt（01 分解/02 调研/02.5 核验/03 行动/04 执行/04.5 复核）及其组件（freeze 契约/evidence 证据要求/owner 责任归属）对最终产出质量与**核验真实性**的贡献是可测量的、不均匀的，且部分是任务类型依赖的；「中间轮次的核验质疑」本身也需要审计其真实性（区分真矛盾 vs 表演性质疑）。

## 可证伪预言

- **P-A（真实性审计，T8-audit）**：历史核验工件中相当比例的「矛盾/质疑」条目通不过三测（具体性/可证伪/反事实）⇒ 表演性质疑存在且可量化（M8 核验真实性率 < 1）。
  指针：`modules/B-pipeline-ablation/stage-ablation/data/cards/TASK-B04-t8-prompt-ablation-matrix.md` §Part A（conf 0.8，任务书显式写下）。
- **P-B（阶段贡献，T8-lit 文献侧）**：multi-stage pipeline 的阶段效应不均且不可独立分配固定份额（阶段依赖/非加性）；无外部反馈的自我修正在推理任务上不改善甚至降级。
  指针：`experiments/T8-lit/lit-survey-pipeline-prompts.md` Q1-Q3（conf 0.9，7 源文献，见 report.md）。
- **P-C（矩阵，T8-matrix）**：删单个 prompt 段（V-noralph 等）会降低 M8；阳性对照 V-nofreeze 删除后 M8 应显著降（若阳性对照不降 ⇒ 整套测量无区分力）。
  指针：TASK-B04 卡 §轴 2（conf 0.7，变体定义显式，效应方向未预注册数值）。
- **P-D（组件因果，c3-v3）**：candidate-freeze/owner-tag/evidence-url 三组件对 truth（核验真实性）有因果贡献；sham（等长中性填充）对照用于排除长度混淆。
  指针：`experiments/T8-matrix/runs/c3-v3/reports/T8-C3v3-final-conclusion-r277.md` §1（conf 0.8，9 配置析因设计显式）。

## 判据

- M8 = Σ(核验条目通过三测的权重)/Σ(全部条目权重)，权重=通道 conf（独立 LLM 交叉 1.0 / agent 自检 0.2 / 未执行 0）；表演型质疑计 0 且单列。
- c3-v3：M8/truth 按 9 配置 × 3 域 × ≥2 seed 析因；J1/J2 双判官 + 仲裁队列。
