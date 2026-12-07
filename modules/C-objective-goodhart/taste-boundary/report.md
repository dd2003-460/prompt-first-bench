# origin: ai
# taste-boundary 报告 — 结论 + 证据指针

1. **S2/S3 判决完成（2026-11-28）**：探针1（#48 耦合图）框架覆盖"能"，但踩观测完备性边界——效度锚在 bench 分数上，且 n=28 不显著（r(cc,depth)=0.100，原 0.738 为 bug 已废弃）。指针：data/verdict-s2s3.md（置信度：中，单探针 n 小）。
2. **MI 探针（q7 budget scan）：spec 探针 n=5 结构性零功效（MI/H=100%, permutation p=1.0 恒等）**——5 档各 1 点时分箱是档的确定性函数，permutation 检验功效恒为零；14-rep 补充探针 p=0.0045 与 log 饱和拟合（R²=0.987）形状层面一致。指针：data/mi-budget-probe-result.md（置信度：中，主探针功效不足的自我声明在文）。
3. **三探针目标函数提取（S1）完成**：#48 激活子图投影 / OOD transfer 判据 / 第三探针，均带"变量+参照+现有测量量+朴素基线"四件套。指针：data/probe-extraction.md（置信度：高，逐探针带源文件行号）。

## 素材缺口
- 第三个探针的 S2/S3 判决未在 verdict-s2s3.md 内完整展开（该文件主要覆盖探针1-2）。
