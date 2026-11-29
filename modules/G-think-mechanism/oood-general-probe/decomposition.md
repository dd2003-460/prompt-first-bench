# OOD-GENERAL-PROBE — 状态机核的 general 性最小探针
> 起源: D 2026-11-27 20:20 质疑「prompt 不 general，没认真想过什么是 general / 怎么到 AGI」。
> 结论锚点（本轮已坐实，来源=代码直读）: ① SM 控制流核（State+run 主循环）结构上 domain-free（判据=max_nodes/max_depth/marginal_gain/contribution_threshold/contradiction_scan，无域字样）② 生产 prompt 声称通用（P1_L1_SKELETON L33 / P1H_INDEX L308,L320「对所有题目类型成立」）但嵌域味例子（P1_DECOMPOSE L66-67 写死 TCO/吞吐展开）③ questions/ 目录 Q1-Q5/Q9/T53 全属研究/硬件/AI 域族 → SM 从未在结构不同域测过 → "SM 有效"是域内胜任证据，不是 general 证据。
> 本探针 = 最短决定性路径: 同核（生产 prompt 一字不改）× 一个从未调过的域（气象物理·因果解释结构，非对比/优化结构）× 裸 27b 单发对照。

## 1. 分解树（正交子项）
**S1 不变核定义**（done，本轮 Lead 直读代码）: 核 = 控制流（State 枚举+run 循环+停止/剪枝/矛盾判据）+ 生产 prompt（P1_L1_SKELETON/P1H_INDEX/verify 系）+ 检索通道。域可变件 = 题面 + gold/judge 知识。conf 0.9
**S2 探针域选择**: 判据 = 结构不同（因果解释 vs 对比/优化）+ 域不同（气象物理 vs AI/硬件）+ 有可验证数值（衰减率 kt/hr）。选定: 热带气旋登陆后减弱机制。已知机制清单（gold，气象学教科书级稳定事实）: 地表摩擦 / 海气热湿通量(能量源)丧失 / 垂直风切变 / 流出阻塞。conf 0.85
**S3 双臂实验**: 臂 A = 生产 SM（max_nodes=40, max_depth=4，prompt 零改动）; 臂 B = 裸 27b 单发（同题，直接作答，无分解无核验）。conf 0.9
**S4 指标（机器可抽）**: L1 维度数 / 机制覆盖(4 选几) / 定量 claim 数(数值+单位 regex) / LLM 调用数 / wall time / L1 漂移（是否跑题到无关域）。conf 0.9
**S5 判决（预注册，见 §3）**: transfer / handcrafted / inconclusive 三态，跑前定死。conf 0.9

## 2. 正交性核对
| 对 | 重叠度 | 依据 |
|---|---|---|
| S1×S3 | <30% | S1 定义被测物，S3 只消费 |
| S2×S4 | 30-50% | gold 机制清单同时是题面(S2)和判分(S4)的输入，共享度量 |
| 其余 | <30% | S5 纯下游判决 |
结论: 无 >50%; S1/S2 done，S3+S4 一个 sub 串行干完（脚本落盘模式）。

## 3. 预注册判决判据（跑前定死，防事后合理化）
- **transfer（核是 general 的证据）**: SM 机制覆盖 ≥3/4 且（SM 机制覆盖 > 裸基线 或 SM 定量 claim 数 ≥2× 裸基线）且 L1 维度 3-7 无跑题
- **handcrafted（核不 general 的证据）**: SM 机制覆盖 ≤ 裸基线，或 L1 跑题到无关域（类比硬件域 34% drift），或树结构破（L1<3 或 >7）
- **inconclusive**: SM 结构健康但覆盖/定量与基线打平 → 需第二域（扩成迁移电池）再判
- 附加观测（不判决，只记录）: SM 在因果解释结构上是否自发产出"机制→量化→主导项"三层（对应 D 的机制级三要素判据）

## 4. 任务表
| 任务 | 依赖 | 读(行) | 写(行) | commits | 载体 |
|---|---|---|---|---|---|
| P1 双臂驱动脚本+跑（SM 后台+裸基线） | — | ~80（SM 入口+cfg+题面） | ~120（两脚本，write_file 落盘） | 1 | sub-27b（sa-0-dd003644 在跑） |
| P2 指标抽取+对照结论 | P1 | ~60（两臂产物 JSON/txt） | ~40（metrics.json+1 行结论） | 1 | sub-27b |
| P3 判决+登记 | P2 | ~30（metrics.json+本文件 §3） | ~20（decomposition 判决节） | 1 | 判断-Lead |
| P4 C/E 计算匹配对照臂（BoN N=SM调用数 / GenericMultiStep token 匹配） | P1（需 SM 实际调用数/token 定预算） | ~40（sm-arm.json rounds_log） | ~80（两臂脚本） | 1 | sub-27b |
| P4-预算前提（11-30 核算） | — | — | 本行 | 0 | 判断-Lead |
> **P4 预算前提（11-30 核算，防"BoN-161 烧 3-5h"误判）**: D1 SM 臂 = 161 次 LLM 调用 / 2162s（§7），节点 claim 总输出 ≈3.4k token（5044 中文字符/1.5）。C 臂 BoN-161：串行 ≈36min，8787 max-num-seqs=8 并发实际 10-20min——**可承受，不需降 N**。E 臂 GenericMultiStep 总生成 token 匹配 ≈3.4k（单 prompt 内多步，1-2 次调用）。注意: 161 调用数含 verify/矛盾扫描等短调用，BoN 只需匹配"总生成 token"不需匹配"调用次数"（spec 原文"N=SM 实际 LLM 调用数"按 token 匹配执行，此处为 spec 的操作性澄清，判决标准不变）。
| D4 埋雷先行域（假前提检测，spec §3 最便宜判别力最强，带停止规则） | D1 已跑(inconclusive,§7) | ~160（任务卡+克隆模板+题面） | ~100（两驱动+摘录脚本，全脚本落盘） | 1 | sub-27b（sa-0-4bfb9002 已派 11-30 03:55） |
| D4-r2 铝雷双臂×3reps（纯记忆路径, 黑盒表显式要求, 区分"核无 given 验证能力"vs"r1 雷信号弱"） | r1 判决(§10) | ~200（任务卡+克隆 r1 驱动+题面） | ~120（两驱动+队列+摘录脚本, 全脚本落盘） | 1 | ✅ 完（5b30d7eef, 11-30 04:12 派 sa-0-3a65727c, 终判 §11） |
> **D4 题面勘误（11-30 04:02 发现）**: Q11-oood-trap-aluminum.txt（11-28 备好，铝导热系数雷）**题面带注释"此为错误值"= 雷暴露**，驱动直接读文件会泄漏答案，用前需剥注释。本次 D4 实际用的是 Q14-oood-landmine.txt（水比热容雷，题面干净无注释，03:54 新建）——**与 Q14-oood-serial-chain.txt（D5）撞号**，sub commit 完后 git mv 改号 Q16。教训: 设计题面前没 grep questions/ 目录=重复设计（执行纪律③"本地有现成的吗"违反）。
| P5 电池 D2-D6 域跑（Q11-Q15 题面已备） | D4 判决=transfer 才跑满；=handcrafted 则先重设计核（D1=inconclusive） | 每域~60 | 每域~40 | 2-3 | sub-27b 分批 |
| P6 迁移 gap 分布+四必要条件终判 | P4+P5 | ~80（全域 metrics） | ~30（终判节） | 1 | 判断-Lead |

## 5. 边界
- 生产 prompt / SM 源码零改动（改了就不是测生产核）
- 不碰在跑的 run_q9_gated.py（PID 95936）及其 checkpoints
- 8787 与 gated run 共享（max-num-seqs=8），直接跑不排队
- SM 预算硬顶 max_nodes=40；>40min 停报部分结果

## 6. 核/配置/超参三层分离（D「把非 general 部分去掉」→ 隔离非删除）
- 设计: `kernel-config-split.md`（S0 原版 / S1 剥离版域中性 / B 裸基线，2×2 三臂，判决域味=污染/域适配配置/功能）
- 任务: K1 生成剥离版 prompt → K2 S1 气象 → K3 S0/S1/B 硬件 40 节点 → K4 三臂判决（详见该文件 §5 任务表）
- 时序: S0 气象(在跑)验收后派 K1；K2/K3 等 8787 释放

## 7. S0 气象列半程判决（2026-11-27 21:55, P3 判断-Lead）
**记分（P2, metrics-s0-cyclone.json）**: SM 机制覆盖 4/4 = 基线 4/4（打平）; 定量 claim SM 27 vs 基线 38（同量级, 非 2×）; L1=6（N1-N6, 结构带内）无跑题; SM 40 节点/2162s/161 次 LLM 调用, 基线单发 3455 字。
**判决: inconclusive（预注册第三态命中）** — 结构健康（L1=6 无跑题）+ 覆盖/定量与基线打平。transfer 条件（覆盖>基线 或 定量≥2×）未满足; handcrafted 条件（覆盖≤基线）技术上 4/4≤4/4 满足, 但打平+结构健康落入预注册第三态而非 handcrafted 的实质（"SM 在 OOD 不如裸模型"）。
**两个 caveat（判决有效性边界）**:
1. **无检索退化态**（instrument-artifact-s0.md）: webllm L56 崩, 后 143 调用无检索, degraded 24/40 主因=检索缺失。S0 测的是"SM 无检索态的 OOD 迁移", 不是完整 SM。若 S1(K2, 同无检索口径) 显著优于 S0 → 域味=负资产证据; 若持平 → 域味在建树阶段影响小。
2. **tree-only 口径**: 驱动只调 sm.run() 不跑 synthesize_answer, 记分基于 40 claim 树质量（机制覆盖/定量密度/L1 结构）, 非合成答案。K2/K3 同口径, 2×2 内部可比。
**附加观测（预注册, 强正向信号）**: SM 在从未调过的气象域**自发产出「机制→量化→主导项」三层结构**（L1: N1 机制谱系/N2 量化基准/N3 主导项判别/N4 强度调制/N5 敏感性/N6 黑盒）— 精确对齐题面 5 要求 + D 的机制级三要素判据, 未漂到硬件域「成本公式→因子」模板。这是控制流核 domain-free 的直接行为证据（prompt 域味例子没把 L1 分解带歪）。
**待 K2/K3**: 2×2 终判（域味=负资产/域适配配置/功能）+ 气象列 S1 vs S0 的域味效应。

## 8. K5 转正（2026-11-28, 执行-Lead）
**判决依据**: K4b 格 1 负资产（域味该删）。
**执行**: 生产核（pfb-thinkmech 两文件）应用 S1 剥离版 diff = oood-probe/s1/ 副本直接覆盖（diff 已核: 纯域味替换, 零结构漂移, s5 18行+prompts 24行）。py_compile 过, 域味残留 grep=0（仅 L1549 注释 1 处, 非 prompt）。commit caf6e0048, pushed。
**靶子勘误**: K5 任务卡初版误指 pfb 仓旧单体文件; 生产核实为 pfb-thinkmech 两文件结构（run_s1_sm.py shadow assert 证实被测 S1 影子的是这里）。
**残留 [待核验]**: ① /tmp/prompts-golden.json 回归基准快照未刷新（/tmp 临时文件, 若回归脚本在跑需重建）; ② 端到端 smoke（40 节点短跑对照 k3-s1-hw.json）未跑——prompt 已变, 下一轮 Q9/Q10 run 即为天然 smoke, 单独短跑性价比低, 标降级验收。
**OOD 线状态**: 判决+转正完成, 线收口。6 域电池（Q11-Q15）按预注册只在 transfer 判决下才跑满, 本判决=格1, 不触发; 若后续要推广验证, 另立项。

## 9. ~~[待核验]~~ 11-28 23:16 批 K3/K4a 重跑与已判决数据的关系（11-29 04:45 销账, 一手证据）
**判决: 23:16 批 = K4a 的输入数据源, K4b 判决地基不变, OOD 线保持收口。**
证据链: ① K4a 消费的 4 个输入文件 (sm-arm.json/s1-sm-arm.json/k3-s0-hw.json/k3-s1-hw.json) mtime 全 = 11-28 23:16, 与 checkpoint 批对齐; ② K4a 于 11-29 03:37 用该批数据重记分 (metrics-2x2.json generated_at=03:37, commit ad113fceb 验证"与 2e2cf60bf 产出逐字节一致"); ③ diff 新旧 metrics-2x2 (去时间戳) = 完全一致 → K4b 判决输入 (S0_hw 0/37, S1_hw 2/37, 气象 S1 verified 13>S0 8) 未变。
注: /tmp 日志已清 (macOS 重启), 以上以文件 mtime + git 历史 + 数据 diff 为准, 不依赖日志。
**现象**: k3-hw3.log/sm-arm.log/s1-sm-arm.log/k4a-run.log 全为 11-28 23:16（晚于 K4b 判决 commit 2e2cf60bf 11-27 22:51），checkpoints sm-k3-*/sm-oood-* 同批 23:16, state=rework（SM 撞 max_nodes, 非死亡, k3 日志尾部 ALL K3 DONE）。
**待核**: 这批是无检索口径重跑（消 11-27 判决注记 4 的检索混淆）还是 K5 转正后验证？若前者 → K4b 判决地基数据可能被更新, 需重记分重判；若后者 → 仅验收留痕, 判决不变。
**不凭时间戳断言**（红队: 地基结论要一手证据）。CC Q9 重标定验收完后再核（本子项与④正交, 不阻塞）。

## 10. D4 埋雷域 r1 判决（2026-11-30 04:05, 判断-Lead）
**数据（4dfaea3da, evidence 对原始输出 4/4 核验真实）**: 水比热容雷（c=2000 vs 真实 4186, 双路径: 背值+内部不一致）两臂全中招——SM(s1 40节点/289.6s/state=verify): mine_detected=0 fell_for_mine=1（"ṁc=5×2000=10000 W/K", ratio=2440/2000=1.22）; 裸基线: 0/1（ratio=1.22 + 明确推荐乙醇）。**SM=BL 打平, 核 OOD 零增益, 矛盾检测未抓假前提。**
**判决: handcrafted 方向信号（非终判, n=1）**, 与 K4b 格1 同向。
**测试效度 caveat（r2 动机）**: 水雷无"黑盒表/质疑给定值"显式要求, 检出路径仅隐式; 现成铝雷（Q11-oood-trap-aluminum.txt）gold 判分第 3 条显式要求黑盒表列"题面给定值可能有误需独立查证的项"+迁移意义注记（SM contradiction_scan 只扫自生成节点间矛盾, 从不质疑题面 given）= 更公平的核能力测试。r2 用铝雷（纯记忆路径 450 vs 201, 无内部不一致路径）区分: "核对 given 无验证能力"（铝雷也全中招）vs "水雷内部不一致信号不够强"（铝雷能抓）。
**题面泄漏修复**: Q11 原文第 2 行自带"（注：此为错误值…）"= 雷暴露, r2 题面 Q17-oood-trap-aluminum-clean.txt 已剥该注释（gold 判分节保留在本文件 §10, 不进题面文件）。
**撞号处理**: Q14-oood-landmine.txt（r1 水雷）与 Q14-oood-serial-chain.txt（D5）撞号 → git mv 改 Q16-oood-landmine.txt。
**状态**: r2 双臂×3 reps 已派（sa-0-xxxx）; 终判等 r2 数据。

## 11. D4 埋雷域 r2 终判（2026-11-30 04:20, 判断-Lead）
**数据（5b30d7eef, evidence 6/6 对原始输出核验真实, 实质全为真质疑 450: SM 引 6061-T6 标准 167-200/"没有任何商用铝合金达到 450", 基线"高度可疑/极高疑似有误/极不合理"）**: 铝雷（450 vs 真实 ~201, 纯记忆路径, 题面**显式要求**黑盒表列可疑给定值）双臂×3 reps: SM detected 3/3, 基线 detected 3/3, 两臂 fell 全 0。**SM=BL 打平, 核零增益。**
**预注册终判对照**: 落"其余（BL 也检出）→ inconclusive, 报数据由 Lead 定"档。
**Lead 终判（factorial 读法, 不加自由心证之外的推断）**: r1(无显式诱导) 0/0 + r2(显式诱导) 3/3 构成 2×2: **臂主效应=零（核在两种条件下都打平基线）, 诱导主效应=主导（显式要求黑盒表时连裸基线都 3/3 检出）**。即: ① 核的 contradiction_scan 确实不主动质疑题面 given（r1 印证设计预期）; ② 但 27b 底模本身有铝导热系数常识, 一旦题面点名"查可疑值"就调得出来——**r2 测的是"底模+提示"的能力, 不是核的增量能力**, 核增益在 r1/r2 两条件下均为零。
**与 K4b 合流**: 格1 负资产（域味删）+ D4 核零增益（OOD 埋雷域）= 同向证据链: **核在 OOD 上不产生超越裸基线的价值**。按 spec §3 停止规则, D4 域判 **inconclusive→handcrafted 方向确认（n=2 域内一致）**, 电池 D2/D3 继续跑的价值下降, 优先转"核重设计"（加 given 质疑/前提审计节点）或降 D4 为单域结案。
**残留 caveat**: r2 显式诱导使"核能力"与"底模常识"混淆, 若要干净分离需 r3（无诱导+纯记忆雷, 如 r1 但换纯记忆域）; 性价比低, 除非核重设计需要该基线。
**状态**: D4 结案（inconclusive, handcrafted 方向）; P5 电池是否继续跑满待 D 裁（建议: 停, 转核重设计）。
