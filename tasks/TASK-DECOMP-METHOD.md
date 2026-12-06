# TASK-DECOMP-METHOD: 正交完备分解方法论调研（现成方法/程序）

【执行前必读】
1. 本任务必须走 1-loop：先读 sop/arena-loop-pipeline.md + loop/prompt-first/00-common-review.md + 01..04.5（仓库内）。
2. 每阶段产出落盘 loop-artifacts/stages/<N>/，阶段判定 pass 才进下一阶段。
3. 完成后 commit + push（含全部 loop-artifacts/）。
4. 通道故障（403/沙箱）→ 报告 Lead，由 Lead 降级本地执行，不得静默跳过 loop。

## 背景（一段）
我们在给 ICML 论文做 buffer 强化时，分解树（7 子项 S1-S7）的正交性和完备性目前靠人工判断，没有可执行的检验。D 要求：找现成的、能保证"正交+完备"的分解方法或程序，不要自己发明。本任务是方法论调研，不是写代码。

## 交付物
`research/decomp-methods-survey-20261206.md`（仓库内），必须覆盖：

1. **方法清单**（每条：定义/正交性怎么保证/完备性怎么保证/有无可执行检查程序/适用域/已知失败模式）：
   - MECE（McKinsey）
   - WBS（PMI 项目管理）
   - Axiomatic Design 公理化设计（Suh 1990；非交互性 non-interacting + 完备性 completeness 两条公理）
   - Design Structure Matrix / DSM（依赖矩阵，耦合检测）
   - 其他你找到的（如功能树、作业成本法分解、决策树分解、DAG 任务分解等）
2. **可执行性**：哪些方法有现成工具/程序能做机械检查（DSM 有矩阵工具；axiomatic 的非交互性可写成约束检查；MECE 有无 checker？）。给出工具名+链接。
3. **组合方案**：针对"LLM 生成的任务分解树"，哪种组合能同时机械验证正交性（子项互不重叠）+完备性（不漏项）？给出可落地的检查流程（输入=分解树，输出=违规清单）。
4. **实战演示**：用 `tasks/T-PUB-1/decomp-t-pub-1-buffer-strengthen.md`（git show 读）作样例，跑一遍你推荐的检查流程，列出该树违反了哪条公理/漏了哪些子项/修正版分解树。
5. 每条结论带来源+置信度；文献真实性自查（arXiv/DOI 可点开）。

## 验收
- 文件落盘 + commit + push
- ≥5 种方法，每种含"可执行检查"判定（有/无/部分）
- 组合方案能写成伪代码（输入分解树→输出违规清单）
- 实战演示节非空且基于真实样例树
