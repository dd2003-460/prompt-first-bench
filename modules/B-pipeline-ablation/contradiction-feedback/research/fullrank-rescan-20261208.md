# F4 题卡全量满秩重扫（10 卡）+ V100 复现

> origin: ai · 2026-12-08 · pfb-factor-level-uniqueness goal F4
> 任务书：`tasks/fullrank-rescan-f4.md` · 上游：F1 `equation-audit-20261208.md` / F2 `equation-design-20261208.md` / F3 检测器 v1.2（decomp 仓 e6367dc，`contradiction-detector-cold.py` + `factor_solver.py`）
> 方法：逐卡判断"宏观量=因子乘积"结构 → 有结构的列因子-方程矩阵，对数域线性化算秩 r（整数指数矩阵，numpy SVD，tol=1e-6）与 d=因子数−r → d>0 标自由方向=合成值嫌疑。**只标注，不改题卡数值。**
> 来源声明：矩阵 1/0 条目均对应下文引用的卡内行号（来源①本轮 read_file/grep 实测）；V100 d 值为本轮检测器实跑回执输出（来源①）；F1/F2 上游数字为来源②（落盘文件）。

## 0. 一句话结论

10 卡中 **7 卡无乘积结构（跳过并注明原因）**，3 卡涉及矩阵：#3 V100 实例卡 **d=1→补锚后 d=0 复现成功**（与 F1/F2 一致），#2 附带实例 d=1 但**无合成值嫌疑**（宏观锚为外部一手源+标准值），#10 核心式为仿射（非纯乘积）走人工判据、唯一纯乘积子项 d=0 全锚定。**未发现已知勘误之外的新合成值嫌疑。**

## 1. 总表

| # | 卡（相对 pfb/） | 乘积结构 | 自由因子数 | r | d | 自由方向 | 合成值嫌疑标注 | 跳过原因 |
|---|---|---|---|---|---|---|---|---|
| 1 | `modules/00-ops/data/cards/outreach/candidates.md` | 无 | — | — | — | — | — | 唯一命中 L400 是姓氏 "Wattenhofer" 的正则误命中，无宏观量 |
| 2 | `modules/A-eval-infra/mechanical-judgment/data/cards/TASK-A12-judge-dual-pilot-selfcontained.md` | 有（附带实例，L2768） | 2 | 1 | **1** | 速率:−1/位宽:+1 | **无**（§2.2 三条依据） | — |
| 3 | `modules/B-pipeline-ablation/contradiction-feedback/data/cards/task-card-t0-35-cold-variant.md` | 有（核心，L58） | 2 | 1→2 | **1→0** | 改前 W:−1/P:+1 | W=3072、P=2.34 合成值（L67 已勘误，本任务只确认不改） | — |
| 4 | `modules/B-pipeline-ablation/contradiction-feedback/data/cards/task-card-t0-35-nominal-gap.md` | 无 | — | — | — | — | — | 全部宏量为双源 spec 直取值（L17-20 声明来源），卡内无因子乘积链；分析结构是账本法比值比较（差异/对称因子），非乘积守恒结构 |
| 5 | `modules/B-pipeline-ablation/stage-ablation/data/cards/stage-ablation/pipeline-checklist.md` | 无 | — | — | — | — | — | L94 "per-candidate spec table（VRAM/BW/TFLOPS/price）" 仅为设计提案（rule 9b），无具体数值/因子链 |
| 6 | `modules/B-pipeline-ablation/stage-ablation/data/cards/stage-ablation/repair-loop-diff-prep-20261124.md` | 无 | — | — | — | — | — | L277 "claim 回写（3.35TB/s → 900GB/s）" 是冒烟测试记录，单个宏量值无因子链（因子链属 #3 V100 题卡，已被 #3 矩阵覆盖） |
| 7 | `modules/D-decomp-state-machine/T53-bus/data/cards/TASK-D06-t53-file-bus/lead-to-cc.md` | 无 | — | — | — | — | — | L22 "带宽需求仅 6.1GB/s" 是引述 N65 claim 的场景派生值，推导式在被引用的 runs-s5-sm-gpu.json 内、不在本卡；卡体是 lead-CC 通信纪要，无题面因子表 |
| 8 | `modules/E-sota-benchmark/drb-bench/data/cards/TASK-B13-t53c-bench-dispatch.md` | 无 | — | — | — | — | — | TDP 是 deepresearch 题目对象（H200 TDP 事实查询，L15），无乘积结构 |
| 9 | `modules/E-sota-benchmark/drb-bench/data/cards/TASK-E01-t53c-dr-sota-research.md` | 无 | — | — | — | — | — | 同 #8 的 5 道题（含 H200 TDP），SOTA 分数调研卡，无乘积结构 |
| 10 | `modules/G-think-mechanism/think-trigger/data/cards/think-trigger/decomposition.md` | 部分（仿射式→人工判据；乘积子项 d=0） | 2（子项） | 2 | **0** | 无 | 无（两因子均 ①类锁定） | 核心式非纯乘积（§2.3） |

## 2. 有结构卡详情

### 2.1 #3 V100 冷门变体题（旗舰实例 + 本轮检测器实跑复现）

- **因子链**（卡 L58 派生量定义）：`bw_peak` 路径 A = `mem_bus_width_bits × mem_pin_rate_gbps × 1e9 / 8`（纯乘除）；路径 B = `mem_bench_read_bytes / (mem_bench_read_time_ms × 1e-3)` = 900 GB/s（经验锚，右端常数）。
- **自由因子**：W=mem_bus_width_bits=3072、P=mem_pin_rate_gbps=2.34。RB/RT 是经验锚常数（锁宏量不锁因子），CC/CLK/sm_count 等为 given 锁定（F1 §2.2 口径：given 锁定因子不计入自由因子数）。
- **改前矩阵**（F1 §2.1，本轮引用）：行=W,P，列=E1(bw 物理闭合)；E2 作为常数锚保留在右端 → 有效 M=[[1],[1]]，shape (2×1)，σ=[1.414214]，**r=1，d=2−1=1**，自由方向 (W:−1, P:+1) = 乘积守恒线 W·P=const。
- **改后矩阵**（F2 §3）：+E4（P 锚 1.752）+E5（W 锚 4096）→ 2×3，σ=[1.732051, 1.0]，**r=2，d=0**。
- **本轮检测器实跑（验收锚，来源①）**：
  - fixture：decomp 仓 `bench/runs/two-layer/numeric-v5-cold-e2e/dryrun/clean.json`（承诺 W=3072/P=2.34 的合成表）+ 同目录 `question-values.json`；检测器 `projects/decomp/bench/scripts/contradiction-detector-cold.py`（decomp e6367dc）。
  - 命令 1（改前）：`... clean.json out.json --question-values qv.json --device tesla-v100-e1-only` → rc=2，verdict=indeterminate，factor_report：classification=multi_solution，**rank=1，n_factors=2，degrees_of_freedom=1**，free_directions=[[mem_bus_width_bits,−1],[mem_pin_rate_gbps,+1]] → **改前 d=1** ✅ 与 F1/F2 一致。
  - 命令 2（改后）：同 fixture `--device tesla-v100` → rc=1，verdict=contradiction，factor_report：classification=unique_solution，**rank=2，degrees_of_freedom=0**，violations：W 承诺 3072 相对偏差 25.00%（tol 0.5%）、P 承诺 2.34 相对偏差 33.56% → **改后 d=0** ✅ 与 F1/F2 一致（F2 §3 解空间演示的两路互洽即此行为的代数面）。
- **标注**：W=3072（Titan V 值误植）、P=2.34（为凑 900 GB/s 宏观锚选定）= 合成值；卡 L67 已有 2026-12-08 勘误注记，本任务只确认标注、**不改数值**（数值修改是另一条线）。

### 2.2 #2 TASK-A12（附带实例，L2768）

- **原文**："LPDDR5X 单颗 8533 MT/s × 256 bit ≈ 273 GB/s，要 442 需 384 bit 以上或双通道堆叠"（DGX Spark 边界论证 O3）。
- **因子**：引脚速率 R=8533 MT/s、通道位宽 Wc=256 bit；宏观锚 273 GB/s 来自**外部双源**（卡 L981：spheron 2026-10 / guaardvark 2026-10），非卡内构造目标。
- **矩阵**：2 因子 × 1 有效方程（乘积守恒，锚值在右端）→ 与 #3 改前同构（2×1），**r=1，d=1**，自由方向 (R:−1, Wc:+1)。
- **乘积复算（本轮 python 实测）**：8533e6 × 256 / 8 / 1e9 = **273.056 GB/s**，与 273 差 **0.0205%**。
- **嫌疑判定：无**，三条依据：① 宏观锚是外部一手源（V100 病理 = 宏观锚是内部构造目标、因子反推拟合；本例方向相反——锚先行、乘积只是合理性核对）；② 8533 MT/s 是 JEDEC LPDDR5X 标准档位、256 bit 是标准通道配置（行业常识单列值，非编造）；③ 乘积差 0.02% 不构成拟合关系。
- **残留风险（标注）**：卡内两因子无单列来源引用 → 若该数值未来进入题卡数值承诺，按 SOP §4 步骤 5 补 2 条独立锚后方可免检。

### 2.3 #10 think-trigger decomposition（L133，T8b 行）

- **N-5.2 带宽门核心式**：`BW_floor = r×(W_bytes + n×KV)`（及 32K 画像下"等价下限 527/787/1327 GB/s"）——**仿射式（乘法+加法耦合）→ 对数域线性化失效**（F1 §6 边界声明：纯乘除才等价）→ **非纯乘积结构，走人工判据**。
- **伴随纯乘积子项**：每卡有效带宽 = `bw_peak × η_bw`——2 因子，bw_peak 为 ①类（KB 规格单列值）、η_bw=0.80 为 ①类（取自 calc.py）→ 两因子均已锚定 → **r=2，d=0**，无自由方向、无合成值嫌疑。
- 备注：该式的完整推导链与被引 `exp-results/` 文件不在本卡内，本矩阵只覆盖卡内可见结构。

## 3. 跳过卡证据（#1/#4/#5/#6/#7/#8/#9）

- **#1**：`grep -i 'GB/s|TFLOPS|TDP|Watt'` 唯一命中 L400 "Estermann / R. Wattenhofer"——姓氏尾串 "Watt" 误命中；全文 730 行是套磁候选人名录，无任何硬件宏观量。
- **#4**：三卡 spec 表（L7-15）每个宏量都带双源来源声明（L17-20：NVIDIA 官方 + TechPowerUp，"✅已验"）；卡的矛盾设计是排序反转+账本法（L55-80），比值结构中对称因子抵消——无"因子乘积=宏量"的卡内推导链可构成矩阵。
- **#5**：L94 上下文是 v13 GPU 50-rep 结果复盘+"需要 per-candidate spec table（VRAM/BW/TFLOPS/price）……已提交 rule 9b"——规格维度是提案对象，无实例数值。
- **#6**：L277 上下文是 Fix-A/B 冒烟测试断言 4（"claim 回写 3.35TB/s → 900GB/s"）——900 GB/s 是 V100 带宽的单一宏量值回写，卡内无 W/P 因子链。
- **#7**：L22 引述 N65（"带宽需求仅 6.1GB/s，瓶颈是显存容量"）及其场景限定（batch=1/单流/3s/token）；6.1 GB/s 的推导式在被引 runs 文件内，本卡是通信纪要（L1-L396 全为 lead-CC 裁决/状态记录）。
- **#8/#9**：两张卡共用同一组 5 道 deepresearch 题（#8 L13-19、#9 L14-19），H200 TDP 是事实查询题面；#9 是 SOTA 分数调研，输出为分数 JSON——均无乘积结构。

## 4. 诚实声明

- **只标注不改数值**：10 张题卡本轮零改动（git diff 仅 research 新文件 + SOP §4 两处）。
- **范围**：10 卡 = 任务书清单（design.md 2026-12-08 实测清单，187 张中 grep GB/s|TFLOPS|TDP|Watt 命中）；清单外卡未扫（负断言带范围：本文件结论仅覆盖该 10 卡）。
- **口径约定**（承 F1 §2.2）：given 锁定因子不计入自由因子数；宏观锚方程（经验锚/外部 spec 锚）只锁宏量不锁个体因子，计为右端常数。
- **秩可复算**：#3/#2 均为整数指数矩阵，奇异值解析可算（#3 改前 σ=[√2]、改后 σ=[√3, 1]；#2 同 #3 改前结构）；#3 的检测器回执可由 §2.1 两条命令逐字复跑。
- **#2 "无嫌疑"判定是结构推断**（外部锚+标准值），8533 MT/s 与 256 bit 本身本轮未对 JEDEC/GB10 datasheet 重新核验（conf med，超出本任务范围）；若需升级为 high conf，按 SOP §3 走外查。
- **#10 的仿射判定**意味着 N-5.2 类公式（带宽下限=速率×(权重+KV)）不在机械判据覆盖内——这是 SOP §4 机械判据的已知边界（只覆盖纯乘除），此类结构继续走人工判据兜底。
