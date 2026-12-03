# T20c 工作点层修法设计（仅方案，不改码）

# origin: ai
# 日期: 2026-12-04 · 载体: sub-27b · 上游: t20b-receipt-20261203.md + Lead 方向裁决（2026-12-04 OOB）
# 状态: 设计完成，待派发实现

## 0. 前提与裁决（实现者必读，勿误读）

**Lead 裁决（2026-12-04，本设计的基线前提）**：
- **改动 1（`use_contrib_predicate` 贡献谓词）已裁决放弃、退回**。根因：对性价比选型题，"最终答案会不会用到这个值"分不清 SKU 枚举和选型值——每张卡的具体值恰恰就是答案本身，谓词把过程因子连锅端（ON 臂逐轮误杀 6→25→34）。前提在选型题上坏了，调阈值救不回来。**T20c 不修谓词、不碰 `necessity_contrib_prompt`，验收跑里该开关保持关闭**（necessary 判据回到原"新颖性"谓词，即 OFF 臂的行为基线）。
- **改动 2（inst-leaf-sep 结构性规则）保留并强化**，是 T20c 的唯一主修法。
- **改动 3（`contrib_all_depth`）搁置**（验收跑保持关闭）。
- `stop_by_density`（改动 2-iii）随改动 2 保留，阈值口径见 §6 风险 R5。

**T20c 要修的病**：乘积展开的残余形态——"SKU 名 + 公式/计算"的混合节点（工作点节点）继续当父递归，每卡长出一棵小工作点子树。D 12-04 修正的目标形态：**硬件维度不可避免（性价比=性能/价格是直积），砍的是乘积展开；正确形态 = 每卡一行工作点表（一个节点列完所有卡取值），或工作点节点本身是叶子**。

**对 Lead 根因定位的一处更正（诚实登记，影响修法设计）**：
Lead 上下文说"混合节点没被 INST 分类器抓中"。本轮用 ON 臂树 + s1 副本运行时精确代码回放核验（来源：本轮工具输出）：N49/N50/N51 的 claim 实际**能被** `classify_inst_proc` 判成 INST（claim 里含 80GB/192GB，SPEC_RE 命中）。真正的泄漏路径是**豁免洞 + 出生滞后**，不是正则漏判（详见 §1 RC1/RC2）。W 规则仍然必要（§3.1 给了正则确实漏的形态），但主修法是堵豁免洞 + 出生时归并，不是加强正则。

## 1. 失败取证（ON 臂 35 节点树，全部来自本轮 json/log 解析）

### 1.1 精确拓扑（非叶节点及其子）

```
L1  N1→{N5,N6,N7}   N3→{N11,N12,N13}   N4→{N15}          ← 合法结构层
L2  N11→{N34,N35,N36}  N12→{N37}  N20→{N44,N45}  N22→{N46}  N24→{N48,N49,N50,N51}
L3  N48→{N59,N60}    N49→{N61,N62}    N50→{N63,N65}    N51→{N63,N65}
```

违规非叶节点（验收靶①）：
- **N49/N50/N51**（L3，H100 / M2 Ultra / A100 工作点，"C_max = floor((80GB-54GB)/17.2GB) = 1 流 … 总成本/成功任务 ≈ $0.000055" 形态），各挂 2 个 L4 子。
- **N48**（L3，公式节点 "T_task_base = T_prefill + T_decode … 在 H100 上…"，classify=PROC），挂了 2 个 per-SKU 工作点子 N59/N60。
- **N59–N62**（L4，跟着工作点/公式父长的子）。
- 病理副产品：**N63/N65 双父**（parent_ids=['N50','N51']）——per-SKU 递归的结构性症状，T20c 不修，登记在册（§6 R6）。
- 准入豁免合法节点（Lead 清单，勿误伤）：N1/N2/N4/N5/N7/N11/N12/N13/N15/N20/N24/N36/N63。其中 N36（claim 含"排除"）、N63（claim 含"下限"）靠 claim 词汇豁免，N20 靠"筛选/排除"豁免——**收窄豁免后这三个必须仍豁免**（§3.3 探针已验）。

### 1.2 逐轮时间线（t20b-on.log 实证）

| 轮 | 事件 |
|---|---|
| r2 | frontier=L2。N24（成本公式，PROC）展开 → 生出 N48/N49/N50/N51。inst-leaf-sep 本轮只拦了 N21/N23（L2 纯 INST）。**N49-51 是新生节点，本轮不被检查（RC2 滞后）**。N24 是 quotient → 子节点继承 edge_type=quotient（s1:1312-1314）。 |
| r3 | frontier=L3（13 节点）。inst-leaf-sep 拦了 8 个 INST（N34/35/37/44/45/46/55/56）。**N49/50/51 未被拦——因为它们 edge_type=quotient，`is_admission_exempt` 的 `edge_type != "cartesian" → True` 分支把它们当"准入/约束子树"豁免了（RC1 豁免洞）**。N36 靠 claim"排除"豁免（合法）。随后 edge-classify 把 N49/50/51 判 quotient，生完子后 edge-reclassify 又以"子维度是 FP16 vs INT8 不同量化策略的独立评估场景"为由翻成 cartesian（RC4：复核器给 per-SKU 展开背书）。r3 末 lv_max=4 → `max_depth=4 hit` 终止。 |

### 1.3 根因分解（四条，正交）

- **RC1 豁免过宽（主因）**：`is_admission_exempt` 的 `edge_type != "cartesian" → exempt` 把一切 quotient 节点都豁免了。而工作点节点恰恰是计算型（quotient 是计算节点的通用标签，不是准入子树的标签）。N49/50/51 正是从这里漏过 r3 的 inst-leaf-sep。
- **RC2 出生滞后一拍**：叶子化闸门只在轮首 frontier 计算时跑，round k 出生的节点最早 round k+1 才被检查。若 loop 在 round k 终止（深度墙），这批节点终生不被检查。N49-51（r2 生）赶上了 r3 的检查但被 RC1 放行；N59-62（r3 生）连检查都没赶上。
- **RC3 公式父节点**：N48 型"公式 + 嵌入某 SKU 算例"节点 classify=PROC，合法进入 frontier 展开，子节点是 per-SKU 工作点（N59/N60）。父节点本身无罪（它是表头），但子节点必须在出生轮被叶子化。
- **RC4 edge-reclassify 反馈洞**：三边复核看到 per-SKU 子后把父翻成 cartesian（"独立评估场景"），语义上给要禁的展开背书。T20c 不改 reclassify 逻辑（它本身没错，错的是让它跑在叶子化之前），靠"出生即归并/即叶子化"让 reclassify 无从背书。

## 2. 目标形态（验收靶 v2 对齐）

1. **每卡一行工作点表**：同父下 per-SKU 同轴工作点兄弟 → 归并成一个"工作点表"节点（每卡一行取值），该节点是叶子。例：N24 下的 N49/50/51 → 单节点 `工作点表（每卡一行）：H100: C_max=1流, T_task=12.2s, 成本≈$0.000055/任务 | A100: C_max=1流, T_task=20.2s, 成本≈$0.000042/任务 | M2 Ultra: C_max=20流, T_task=6.08s, 成本≈$0.00000056/任务`。
2. **或工作点节点本身是叶子**：归并不触发时（单卡、或不同参数轴），工作点节点强制叶子，不再生子。
3. 硬件值保留在叶子里（直积维度不砍），砍的只是"每卡一棵子树"。

验收靶 v2 三条：① SKU/工作点节点必须无子节点（非豁免 INST/W 节点非叶数 = 0）② 深层增量主体是过程因子（深层 W/INST 占比 < 30%，过程因子为主体）③ 信息密度 > 0.146（judge 命中/节点，基线 212 节点 run）。

## 3. 修法（四条规则，全部确定性、零 LLM、可审计）

### 3.1 规则 W：工作点识别判据（比纯正则更 general）

**语义定义**：节点 claim 是"公式/过程在单个具体 SKU 上的求值结果"（SKU 标识符 + 针对该 SKU 的计算结果同时在场）⇒ 工作点 ⇒ 叶子。

**判据（三条件同时满足）**：
1. **单 SKU 族绑定**：alias 折叠后恰好 1 个 SKU 族。折叠表：`Mac Studio|MacBook|M[1-4] (Max|Ultra)` → `APPLE_SILICON`（同一硬件族的别名/代际，避免 "Mac Studio M2 Ultra" 被数成 2 个 SKU）；GPU 型号各自独立（H100≠A100）。多 SKU（对比型 claim，如 N22 "H100: ~3 streams; A100: …"）= 天然表格形态，不是工作点，放行。
2. **SKU 在主语位**：首个冒号（中英文）之前的头部（≤40 字符）内出现 SKU。语义：claim 是关于这张卡的陈述，而不是"公式 + 顺带举例某卡"。N48（头部是 "单任务基础耗时 T_task_base 由 Prefill 和 Decode 组成"，H100 出现在后文算例位）→ 不满足 → 不误杀公式父（N48 的子由规则 B/M 管）。
3. **计算痕迹**：claim 含求值结果标记——`= 数字 / ≈ 数字 / floor|ceil / tok/s|token/s / C_max / T_task|T_prefill|T_decode / 流（并发流数）/ 摊销 / $ 或 USD 或 /min / /hour`。

**为什么比 T20b 双条件正则更 general**：正则双条件要求 SPEC_RE 单位（GB/TFLOPS/W…）命中。形态 "H100 工作点：C_max=1 流，T_task=12.2s，成本 $0.000055/任务"（无 GB 类单位，纯计算结果）会被 T20b 判 PROC 漏掉；W 规则的第 3 条件覆盖它。反过来 W 不会误杀纯规格事实节点（"A100 80GB 带宽 2TB/s" 无计算痕迹 → 非 W，仍走 T20b INST 路径）。**W 与 INST 是并集关系**：叶子化条件 = `classify_inst_proc == INST OR is_workpoint`，两条路径任一命中即叶子。

**本轮双臂回放（0 LLM，来源：本轮工具输出）**：
- ON 臂 35 节点：W 命中 = {N36, N46, N49, N50, N51, N55, N56, N59, N60, N61, N62, N63, N65}（13/35）。违规者 N49/50/51/59/60/61/62 **全部命中**；N48 不命中（主语位是公式名，符合预期，由 B/M 管其子）；N36/N63 命中但 Lead 清单里本属合法豁免叶子（已是叶子，无伤害）；L1/L2 结构节点（N1-N24）零命中（多 SKU 或无 SKU）。
- OFF 臂 199 节点：W 命中 21，其中非叶 7（N40/N47/N48/N49/N71/N72/N98，全是 "RTX 4090/H100/A100 + 计算结果" 工作点型）——**7/7 全被 W 抓到**，说明该规则在发散基线上同样有效，不是对 ON 臂过拟合。

### 3.2 规则 B：出生轮拦截（修 RC2 滞后）

**插入点**：`self.nodes.extend(deduped)`（s1:1469）之前，对本轮存活候选逐个打标签 `nn.wpoint = is_workpoint(nn.claim)`（NodeRecord 加字段，默认 False，序列化进 ckpt/json）。
**消费点**：轮首 frontier 计算（s1:1235-1251 的 inst-leaf-sep 块）扩展为：`frontier 排除 (INST 非豁免) OR (wpoint 非豁免)`。frontier 过滤时对存量节点现场重算 `is_workpoint`（确定性零成本，不依赖 ckpt 是否带新字段）。
**效果**：
- 同轮出生的工作点兄弟先被规则 M 归并（见下），归并表节点本身是叶子（wpoint 表形态，`工作点表` 词汇 + 多 SKU → 不进 frontier）。
- 未归并的单个工作点在下一轮 frontier 被排除——且 RC1 修掉后不再有豁免洞可钻。
- 终轮出生的工作点：后面没有轮次，也就没有子节点可生 → 天然叶子，靶①自动满足。
- **RC4 一并消解**：edge-reclassify（s1:1304-1314）只作用于"已生出子的父"。归并后 per-SKU 兄弟不存在，reclassify 没有背书对象。

### 3.3 规则 E：豁免收窄（修 RC1，本设计的主刀）

`is_admission_exempt` 删掉 `edge_type != "cartesian" → True` 分支，**只保留 claim 词汇豁免**（划掉|准入|不可行|排除|淘汰|划除|门槛|下限|资格|筛选）。
**理由**：edge_type=quotient 是计算节点的通用标签（ON 臂 r3 里 N49/50/51 全被 edge-classify 判 quotient），不是准入子树的标签；用它做豁免 = 把所有计算节点豁免出叶子化闸门，而工作点恰恰是计算节点。
**本轮回放（0 LLM）**：收窄后 ON 臂 r3 frontier 排除集 = {N34,35,37,44,45,46,55,56（INST）, N49,50,51（W，原被 quotient 豁免）}；合法豁免 N36（"排除"）、N63（"下限"）、N20（"筛选/排除"）**全部保留豁免**；N11（INST + "下限"）保留豁免（Lead 清单合法）。13 个 Lead 合法节点无一误伤。
**注意**：规则 E 只对 T20c 新开关生效（`strict_admission_exempt`），不动 T20b 原函数的默认行为（开关全关 = 字节级不变纪律不破）。

### 3.4 规则 M：per-SKU 兄弟归并（产出 D 目标形态①）

**触发**：同一父节点下，≥2 个子节点同时是工作点（规则 W），且落在**同参数轴**。
**分组键**：`(SKU 族, 量化档位)`。量化档位 = claim 中出现的 FP16/FP8/INT8/INT4/BF16 token（无则 "ANY"）。同卡不同量化档位 = 真不同的工作点（N61 FP16 单流 vs N62 INT8 多流），不归并，但都各自叶子化。
**同轴判据**：claim 骨架化后 3-gram Jaccard ≥ 0.5。骨架化 = SKU 族→`<SKU>`、数字→`<N>`、LaTeX→`<F>`、单位→`<U>`、标点/空白剔除。
**本轮探针（0 LLM）**：N59 vs N60（同为 Prefill 工作点）jac=0.622 → 归并 ✓；N49 vs N51（同为成本工作点）jac=0.515 → 归并 ✓；N61 vs N62（FP16 vs INT8，不同量化档位）→ 分组键已分开，不归并 ✓；N55 vs N63（Decode 瓶颈 vs INT4 运行，不同轴）jac=0.227 → 不归并 ✓。阈值 0.5 由这 2 正 2 负标定，**样本小，标暂定**（§6 R3）。
**归并产物**：单节点，claim = `工作点表（每卡一行）：<SKU1>: <该行取值> | <SKU2>: <该行取值> | …`（行内容取原 claim 冒号后的计算结果段，截断 120 字符/行）；level = 原兄弟 level；status=pending；parent_ids = 原父；wpoint=True（叶子）。原兄弟从 new_nodes 移除。
**插入点**：fanout cap（s1:1322-1337）之后、Q2 正交性判据（s1:1345）之前——归并减少兄弟对，Q2 少做无用功；归并在 necessary-judge 之前，表节点只判一次。
**日志**：每次归并打印 `wp-merge: parent N24 merged {N49,N50,N51} → Nxx (axis=cost, skus=3)`，供验收审计。

### 3.5 规则 F（可选加固，默认关，不阻塞主线）

公式父节点降级：若某父节点的**全部**子节点都是工作点叶子，且父 claim 自身嵌入单 SKU 计算值（W 的 1+3 条件满足、仅 2 不满足，如 N48）→ 父也标记叶子。作用：防"表头再长一层表头"。ON 臂里 N48 的子 N59/N60 归并后只剩 1 个表节点，N48 自然变"单子表头"，深度墙也会兜底，所以 F 是保险丝不是承重墙。

## 4. 实现接口（给实现者的规格，不含代码）

**载体**：`oood-probe/s1/s5_state_machine.py` + `oood-probe/s1/prompts.py`（prompts 本次预计零改动——不碰谓词）。**不改顶层生产副本**。

**cfg 新开关（ObjectiveConfig，s1:134-139 T20b 块后追加，默认全关 = 行为字节级一致）**：
| 开关 | 默认 | 作用 |
|---|---|---|
| `use_workpoint_rule` | False | 规则 W+B+E 联合：工作点分类器 + 出生打标 + frontier 排除 + 豁免收窄 |
| `merge_workpoint_siblings` | False | 规则 M（依赖 use_workpoint_rule=True 才有 W 判定；单独开无效，实现时 assert） |
| `demote_formula_parents` | False | 规则 F（可选加固） |
| `wp_merge_jac_threshold` | 0.5 | 规则 M 同轴阈值（暂定值，可调） |

**新代码落点（分区纪律：T20C 块紧邻 T20B 块，不插散）**：
- 分类器区（s1:167-195 T20B 块后）：`T20C_APPLE_ALIAS_RE`、`T20C_GPU_RE`、`T20C_CALC_TRACE_RE`、`sku_family_set(claim)`、`is_workpoint(claim)`、`workpoint_skeleton(claim)`、`merge_workpoint_groups(new_nodes, threshold)`。
- NodeRecord（s1:411）：加 `wpoint: bool = False` 字段。
- 主循环：frontier 块（s1:1238-1251 扩展）、fanout cap 后（s1:1337 后插 M）、extend 前（s1:1469 前插 B 打标）。
- 验收跑脚本：`run_t20c_acceptance.py`，arm 配置 = `use_workpoint_rule=True, merge_workpoint_siblings=True, demote_formula_parents=False, use_contrib_predicate=False, contrib_all_depth=False, stop_by_density=True`（密度停随改动 2 保留；阈值口径见 R5）。对照臂 = 既有 OFF 臂（199 节点，已落盘，不重跑）。

## 5. 验证计划

**阶段 1：0 LLM 探针（实现后、验收跑前，全过才许跑 LLM）**
1. W 判据回放：ON 臂 35 节点 + OFF 臂 199 节点，断言 §3.1 表中的命中集（ON 臂违规 7 节点 ⊆ 命中；OFF 臂非叶 7 节点 ⊆ 命中；L1/L2 结构节点零命中）。
2. 豁免收窄回放：ON 臂 r3 frontier 排除集断言（§3.3 表，N49/50/51 进排除集，N36/N63/N20/N11 保留豁免）。
3. 归并探针：ON 臂 N24 子组 {N48,N49,N50,N51} → 断言 N49/50/51 归并成 1 个表节点、N48 不参与（非 W）；N48 子组 {N59,N60} → 归并 1 表节点；N49 子组 {N61,N62} → 不归并（量化档位不同）。
4. 字节级回归：四开关全关跑最小 ckpt 回放，diff 与 T20b 全关产物一致。

**阶段 2：验收跑（1 个新臂 + 复用 OFF 对照）**
- T20c 臂：配置同 §4，同 212 节点那次跑参（max_depth=4、max_nodes=500、stop_criterion=necessary、webllm 关、s1 副本）。
- 对照：OFF 臂（199 节点，`sm-t0-r5e-conv-nobudget-T20fix-off.json`，已落盘）——隔离"W/M/E 规则" vs "改动 1 谓词"的因果（T20b 已证明 OFF 臂发散轨迹与 212 节点 baseline 一致）。

**验收靶 v2 映射（t20b_metrics.py 扩三个指标）**：
| 靶 | 指标 | 判据 | 测量 |
|---|---|---|---|
| ① SKU/工作点无子 | 非豁免 INST/W 节点的非叶数 | = 0 | 树遍历 + 分类器回放 |
| ② 深层主体是过程因子 | L3+ 节点中 (INST∪W) 占比 | < 30% | 分类器回放（OFF 臂基线：W 非叶 7/199=3.5%，W 全体 21/199=10.6%） |
| ③ 信息密度 | judge 命中/节点 | > 0.146 | goldcov judge（依赖 judge 跑完，见 R4） |

**期望形态**：节点数介于 35（ON 臂过抑）与 199（OFF 臂发散）之间，大概率 60-150；深层以过程因子为主体；N24 下出现单个工作点表节点；终止原因看深度墙还是密度停（密度停在硬件主导残树上不触发的问题见 R5，若仍撞深度墙但靶①②③全过，终止项单独议，不阻塞 T20c 验收）。

## 6. 风险与开放问题

- **R1 W 误杀面**：单 SKU 价格事实节点（N34 型 "Mac Studio M2 Ultra 192GB 采购成本 $3,999-4,999"）会被 W 叶子化——可接受：它就是实例化叶子，其子（per-SKU 价格细节）正是乘积展开。监控项：验收跑里 W 叶子化的节点人工抽 5 个看有无真过程因子被压扁。
- **R2 主语位启发式残差**："在 H100 上，…" 句式（SKU 在状语位）不满足条件 2 → 漏判。N48 型由 B/M 兜底（子被叶子化/归并，父最多再长一层）。登记为已知残差，不扩大正则硬凑（扩大 = 误杀公式节点，T20b 教训）。
- **R3 归并阈值 0.5 样本小**：2 正 2 负标定。缓解：所有归并/不归并决策打日志（§3.4），验收跑后复盘调阈值；阈值只影响"表 vs 多叶子"的形态，不影响靶①（叶子化与归并正交）。
- **R4 密度 judge 依赖**：OFF 臂 goldcov 尚未跑（`t20b-metrics.py` 读 `-goldcov.json`，目前只有 ON 臂在跑）。靶③的双臂对照需要 OFF 臂 judge 补跑（0 改码，纯 LLM 调用，可与 T20c 实现并行派）。
- **R5 密度停阈值口径**：`density_stop_threshold=0.5` 是按 T20b 双条件分类器的 PROC 占比标的；W 并入叶子化后，"本轮新增 PROC 占比"的分母里工作点叶子被移出 frontier 但不移出本轮新增计数 → 口径不变，但残树更偏过程因子后 PROC 占比会上升，密度停更难触发。若 T20c 臂仍撞深度墙：先验靶①②③，终止项另立小任务（可能要把阈值按新口径重标，或接受深度墙 + 密度双闸）。
- **R6 双父病理（N63/N65）**：per-SKU 递归的产物，T20c 归并后预期消失（兄弟没了，双父无从发生），但不在验收判据内；若 T20c 臂再现双父节点，单独立项。
- **R7 改动 1 退回后的发散风险**：谓词回到新颖性口径 = OFF 臂行为（199 节点、深度墙）。W/M/E 只压平工作点层，不压总体增长。若 T20c 臂节点数逼近 500 安全阀，说明还需要一个与谓词无关的总体刹车——那是 T20d 的事，不在本设计内（奥卡姆：一次只修一个病灶）。

## 7. 产物清单（预期）

- 设计：本文件（`tasks/t20c-workpoint-fix-design-20261204.md`）
- 改码（实现阶段）：`oood-probe/s1/s5_state_machine.py`（T20C 块 + cfg 开关默认关）、NodeRecord 加字段
- 跑脚本（实现阶段）：`oood-probe/run_t20c_acceptance.py`
- 指标（实现阶段）：`t20b_metrics.py` 扩 wp 三指标（或新 `t20c_metrics.py`，实现者定，倾向新文件不污染 T20b 产物）
- 验收产物：`sm-t0-r5e-conv-nobudget-T20fix-c.json` + 回执 `tasks/t20c-receipt-<日期>.md`
