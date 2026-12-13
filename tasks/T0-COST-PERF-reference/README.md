# T0 参考基线（Lead 本地产出 · 2026-12-14）

**来源标注（D 12-14 澄清）**：热迁移→故障→TCO 的物理层方法论（两段 λ(t)/多通道磨损 Coffin-Manson+EM/D_crit 悬崖/物理-经济层界）出自 **WorkBuddy 研究**（`bench/gold/tco-curve-expansion-20261209.md`，570 行 v4.7），**不是状态机自发研究出来的**。该文数值 12-10 判 INVALID（幻影数据中心参数），但物理层方法论与参数无关，12-13 已迁入正典 T0 gold 树（52→56 节点）。你的 T3 交付应引用 WorkBuddy 方法论 + 正典 T0 参数重标定，不要把它当成"我们自己的发现"。

**用途：对照用，不是答案。** 你的交付必须独立推导，并在 REPORT 里报告与参考基线的差异（一致/分歧/谁对，给理由）。直接抄这里 = 验收失败。

- `formula-7x24-v2.md` — Lead 的 L 公式 v2（共享算力联合约束 α + 缓存 attention 修正）。
- `lead-sensitivity-analysis.py` + `lead-sensitivity-results.md` — Lead 的敏感性实跑（21 变量弹性 + (S,h) 相图）。
- `gold-tree-vs-formula-alignment.md` — Lead 做的 9 个 split 节点公式对齐核对。

**Canonical gold 56 节点原件在本仓**：`bench/gold/tree.json`（56 节点，含 formula/note/children；`bench/gold/tree.md` 是人读版）。
`bench/rubric-v3/ablation/gold-tree.md` 是**废弃旧快照**（37 节点），不要用它做 56/56 验收。X10 的阻塞解除：原件就在这，逐节点 provenance 对着 `bench/gold/tree.json` 做。

**参考基线与你的模型的关键分歧（要你在 REPORT 里正面处理）**：
1. Lead 基线：27B INT4 单卡 24GB 可行（B_max 被 KV 钳到 1）；你的模型：MI300X 类 190GB 整机。两套硬件假设都要保留，按 (S,h) 场景分区。
2. Lead 基线把命中率 h 当最强杠杆（ε=4.17）；你的敏感性里 C 是最大（≈1.84）。差异来源要说清（变量集不同/口径不同/谁错）。
3. 你的 REPORT §1 已指出原 baseline 两个缺陷（attention 按 KV 宽算 FLOP / prefill+decode 取 min）——Lead 已在 v2 公式里修正，对照 formula-7x24-v2.md 核你的实现是否一致。
4. **质量维度口径**：Lead 基线的 L=313 output/$/h 是裸吞吐/成本，**没乘通过率**（真实缺口，D 12-14 指出）；你的模型 L=4.6059 通过/¢ 含 G_pass，对齐任务卡目标函数（L=通过任务/¢）。两套 L 不可直接比，REPORT 必须统一到"通过任务/¢"口径再对比，并说明 G_pass 的取值依据（任务画像：通过率<100%，做不对重做）。
5. **4×V100 强制候选**：D 的实际硬件条件是 4×V100（4×16G TP=4=64GB，CC7.0 无原生 FP8，900GB/s/卡，二手 ~¥1000/卡）——必须作为独立候选参评并给出 (S,h) 适用域，不许因"缺数据未参评"整体跳过（上一轮 general-solve-t0 的 R10 就是这么把 V100 整族排除的，这次缺数据要标[待核验]补查，不是出局）。
6. **agent 工作效率口径**：任务画像 90:9:1 是假设，不是 D 的 autoresearch agent 实测 trace。REPORT 要声明：画像换成真实 trace（每任务 token 消耗/重试数）时结论的敏感性方向，至少定性说明哪个画像变量最影响排名。
