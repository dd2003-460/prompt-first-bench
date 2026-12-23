# decomp：meta-elicitation（教模型找方法的方法）文献调研

> # origin: ai · 2026-12-22 · D 授权（"可以"）
> 触发：D 问"有调研吗，或者这方面研究针对不同模型局限很大？"——指"教模型自己发现缺失维度"（meta-instruction / 二阶指令引出）这条线。
> 本地状态：F 模块 litsurvey 只有 prior-art-prompt-optimization（OPRO 那条线，方向相反）；本主题本地空白。

## 分解树

| 子项 | 内容 | 缺口 | ROI（价值/成本） | 处置 |
|------|------|------|-----------------|------|
| S1 术语对齐 | 文献里"教模型找方法"叫什么（meta-instruction / higher-order instruction / elicitation / self-verification / self-asking？），与 prompt 优化线划界 | 无本地锚点，凭记忆的术语表 conf 0.5 | 高/极低（术语定搜索词，错则全盘偏） | 保留，arena 首问 |
| S2 代表工作 | ≥5 篇代表（机制/激活什么/实测规模范围），arXiv ID 核验 | 本地空白 | 高/低 | 保留，arena 核心 |
| S3 模型依赖 | 二阶指令的规模/能力门槛实证（IFEval 跨模型、CoT 收益曲线、self-consistency 规模依赖）；"让模型自己想该问什么"在什么规模开始 work | 本地空白；T2c 只有 27b 单点数据 | 高/低 | 保留，arena 核心 |
| S4 可迁移性 | 同一 meta-prompt 跨模型性能差；有无直接测"同 prompt 跨模型 transfer"的先例 | 本地空白 | 中高/低 | 保留，arena 核心 |
| S5 落回我们架构 | 对 gate-split 的启示（通用层哪部分模型无关/哪部分吃指令遵循） | 依赖 S1-S4 | 高/零（Lead 汇总，不占 arena） | Lead 自己做 |

## 矛盾检查（定义处）

- 无承诺数值节点（纯文献调研，无公式推导），defgate 不适用。
- 先验锚点（待 arena 核验，conf 0.6）：① IFEval 类测量显示模型间二阶指令遵循差距大；② CoT 有小模型收益递减/为负的实证；③ elicitation 社区共识"prompt 决定引出下限、模型决定上限"。三条均为凭记忆，本轮调研的目的就是把它们升级成带出处的 ①/② 类事实。

## 执行路径

- 通道：arena agent mode（红线 1 首选），无仓库绑定·自包含任务卡（12-09 affine 先例），回执走对话提取。
- 任务卡：`arena-meta-elicitation-survey-20261222.md`（同目录）。
- 落盘：`pfb/modules/F-theory/research/arena-meta-elicitation-survey-20261222-result.md`。
- 交叉验证门禁：arena 会话内 ≥2 独立回答（不同对战轮次），矛盾记录+核实；引用 arXiv ID 逐个验真。

## ROI 排序结论

S1→S2→S3→S4 全保留（都是低成本低价值项），S5 Lead 收口。无砍项。
