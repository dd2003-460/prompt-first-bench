# origin: ai · 2026-12-08 · 五段补全（据实验总线既有文档反推，未显式预注册的标'反推'降 conf）
# design — stage-ablation（控制变量矩阵 + 操作化）

## 控制变量矩阵

| 维度 | 取值 | 说明 |
|---|---|---|
| 臂（pipeline 复杂度） | S0 直接答 / S1 +分解 / S2 +arXiv 检索 / S3 +交叉验证 / S4 +结构化输出 / S5 完整流程 | 复杂度递增，每臂独立 prompt |
| 题目 | Q1-Q5（GPU 硬件调研）+ Q9（AGI 预算）+ T0/T35 系列（OOD 探针） | 题面在 experiments/stage-ablation/questions/，gold 锚点在 gold/（定性规格，非数值目标） |
| 模型 | qwen3.8-27B（本地 LM Studio :8787）；gptr 对照臂 = GPT-5.2 | 温度/seed 见各 run 配置 |
| 重复 | 每臂 ×3 run（T17 n=90）；T22/T24/T26/T27/T35 各 r1-r3 | rep=独立实验，round=状态机内部轮次（命名纪律见 experiments/stage-ablation/VERSION.md） |
| judge | 同族 qwen3.8-27B（gate-fixed）/ 异族 arena GPT / 半异源 Qwen2.5-7B / 机械 mech-formula-judge-v1（L1-L5 确定性） | judge 身份是显式自变量（H1 翻转的来源） |
| 评分维度 | M1 覆盖 0.25 / M2 诚实 0.20 / M3 结构 0.15 / M4 准确 0.20 / M5 来源 0.10 / M6 一致 0.10 | score.py 内权重 |
| 版本线 | v1→v19 连续（s5_pipeline → s5_state_machine → langgraph） | 权威映射 experiments/stage-ablation/VERSION.md |
| 基座 prompt | formula / text / minimal / method / method_challenge | 子标签，不动主版本号 |

## 操作化

- 跑：experiments/stage-ablation/ablation_harness.py（S0-S8 臂）/ s5_state_machine.py（状态机臂）/ ablation_driver.sh；派发前三轴对齐检查 PREFLIGHT.md（题面↔gold↔判官变量轴一致，Q3 事故最小修复）。
- 判：score.py（6 维）+ gates.py（保守后检查：数字锚点/冲突/限制声明）+ mech-formula-judge（确定性公式闭合，与 LLM 覆盖维度互补）。
- 汇：ablation_stats.py / raw-data-full-perdim.json（90 run × 6 维同源分 + arena M1 + 半异源 7B 汇编）。
- 数据地图（哪里产生/存哪/格式/有效性）：experiments/stage-ablation/DATA-INVENTORY.md（2026-12-01 起以此为准）。

## 已知口径陷阱（反推自 DATA-INVENTORY/INDEX，conf 0.6）

- M5≈0 是度量口径问题（来源在独立 sources 字段，行级锚点检测失明），不是能力问题。
- M1 事实准确率受 27B 知识天花板限制（硬件细节记错），prompt 工程不可解。
- 结构化 nodes 格式 vs 纯文本 output_text 两种 run 输出，判分器需各自适配（2026-12-01 加 render_model_nodes 兜底）。
