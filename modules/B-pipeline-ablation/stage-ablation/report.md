# origin: ai · 2026-12-08 · 五段补全（结论抽取自既有报告，每条带文件指针）
# report — stage-ablation

## 结论（按证据强度排序）

1. **judge 依赖性是本总线核心证据**：同一份 90-run 数据，同族 27B judge 判 H1（分解有益）CONFIRMED（S1-S0 = +0.129, gate-fixed），arena 异族 GPT 判 REFUTED（-0.187, Q1）。符号翻转，非幅度差异。
   指针：`modules/B-pipeline-ablation/research/T17-stage-ablation-final-report.md` §核心结果/跨 judge 对比（conf 0.85，两轮报告一致：`modules/A-eval-infra/reports/T17-stage-ablation-final-report.md` 同文）。
2. **H2（检索增益）judge 敏感但方向一致**：同族 +0.218 CONFIRMED，异族 +0.026 weak——异族对「检索+验证」类增益敏感度远低于同族（幅度差 8×）。
   指针：`modules/B-pipeline-ablation/research/T17-stage-ablation-final-report.md` §H2/H3（conf 0.8）。
3. **H3（交叉验证增益）两 judge 一致近零**（同族 +0.038 / 异族 -0.006）⇒ 交叉验证在当前口径下无边际贡献，最稳健的阴性结果。
   指针：同上（conf 0.8）。
4. **M1 事实准确率是 27B 知识天花板**（均分 0.60，拖累最大）：硬件细节（HBM 带宽/PCIe 代数）系统性记错，gold 核心矛盾点（PCIe vs SXM 带宽比 1.68x）系统性漏掉——prompt 工程不可解，换更强模型或强制查 datasheet 才有出路。
   指针：`experiments/stage-ablation/INDEX.md` §当前瓶颈（conf 0.7，11-05 数据，后续 run 未重估）。
5. **M2/M5≈0 是度量口径问题非能力问题**：M5 因来源在独立 sources 字段（行级锚点检测失明），M2 因 fact/inference 标签覆盖率≈0。
   指针：`experiments/stage-ablation/INDEX.md` §当前瓶颈 + `experiments/stage-ablation/DATA-INVENTORY.md` §二（conf 0.75）。
6. **T35 机械 judge 收口（12-05）**：mech-formula-judge-v1（L1-L5 确定性）量 T35 = 127 节点、parseable 0.9685、formula 节点 123——机械公式闭合维度与 LLM 覆盖维度互补，可用于无 LLM 的结构判分。
   指针：`experiments/stage-ablation/oood-probe/mech-judge-T35.json`（conf 0.9，机器产物直接读数）。
7. **max_nodes 预算参数是下界非上限**（单轮 decompose 展开整个 frontier，一轮可冲过预算）⇒ 干净预算轴需逐节点 enforcement；真正自变量=实际节点数。
   指针：`modules/F-theory/agi-budget-paper/data/cards/stage-ablation/decomposition-research-agi-budget.md` §K7 执行发现（conf 0.8，11-22 实测）。
8. **预算买体量不买质量（cov 轴 ~300 节点饱和）**：GPU 域池化 50:0.463→300:0.579→719:0.643 单调升但 cov 轴 300 后饱和（0.358 vs 0.352），struct 轴机械台阶继续升非质量。
   指针：`modules/F-theory/agi-budget-paper/data/cards/stage-ablation/decomposition-research-agi-budget.md` §K7 Pareto 首跑+新口径重评（conf 0.7，n 小处已显式降级）。

## 缺口（未闭环）

- **新两层 judge（decomp-bench 仓 12-07 建成）未在本总线 T0 上跑过**：卡点 = T0 无新格式 tree.json（gold-tree-json-4trees goal 的精确缺口定义）。老机械 judge 已收口（结论 6），新 judge 待跑。
- T23-v2 的 69KB per-dim 明细卡在 arena workspace（GitHub App token 只读），只有 arm-level 汇总落盘。
  指针：`experiments/stage-ablation/INDEX.md` §当前瓶颈#4（conf 0.8）。
- H1 异族 judge 只覆盖了 Q1 一题（arena GPT），跨题稳健性未测。
  指针：`modules/B-pipeline-ablation/research/T17-stage-ablation-final-report.md` §跨 judge 对比（Q1 only）（conf 0.8）。
