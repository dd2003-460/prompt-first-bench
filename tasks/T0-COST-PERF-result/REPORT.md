# 27B 本地推理成本研究：可复算先行稿

状态：**未验收**。完成的是数学原型、先行文献与假设情景，不是实测硬件采购结论；Gemini/Battle/独立 Reviewer 待 Lead，gold 56 原文待补。结论依赖指定架构、软件、成本和任务质量，不能称为论文级已完成。根目录 `BLOCKED.md` 是历史记录，路径阻塞已由 main `1359917f7` 解决；交叉验证按修订任务书转为请求。

## 1. 口径与一组可代入的 L

取 64K = **64,000**（不是 65,536），每次 57,600 已缓存共享前缀 + 5,760 新输入 + 640 输出。缓存长度比例不是命中概率；假设前缀每请求 token 完全相同、热驻留、全部命中。64Ki 需输入 C=65536 重算；实际不一定支持该上下文。预算为整机购置与电费，不是云 GPU 价格。

保留任务根 `L=u λ_raw G / c_hour`，成本统一 **美分/小时**，实现中 `c_hour=100*c_$`。若故障已影响 u，不能再把相同的业务损失计入 repair。非 iid 重试时 G 解释为长期成功任务/尝试之比、每次平均资源应与之匹配；无法假定同一次错误无限重试可成功。所有单位十进制 GB。

固定架构假设 P=27.4e9，64 层，Q 总宽度 8192，KV 8×128，FP8 KV，一乘加 2 FLOP，单次加载权重共享于 batch，prefill 不跨 batch 复用新输入；代入前必须核实实际模型。令 C 上下文，x 新输入比例，o=.01，S=(1−x−o)C，Q=xC，O=oC，K 每 token KV bytes，W 和 M 为 GB，n 为并发，额外工作区固定 2 GB。则

```
F_pre = 2 P Q + 4 layers × query_width × (Q S + Q(Q+1)/2)
F_dec = 2 P + 4 layers × query_width × C
n_cap = floor((M − W − 2 − S K/1e9)/((Q+O)K/1e9))
t_step(n) = max((W + n C K/1e9)/(B η), n F_dec/(F μ × 10^12))
t_pre(n)  = n F_pre/(F μ × 10^12)
λ_raw(n)  = 3600 n / (t_pre(n) + O t_step(n))
c_$(h)    = capex(1−residual)/T + power × electricity + repair/mtbf
L(n)      = u G λ_raw(n)/(100 c_$(h))
```

在 `1≤n≤n_cap` 且 **decode phase** `1/t_step≥20` 下枚举 n，使 L 最大；无候选则不可行。`max` 是单步 roofline 近似，prefill 后串行 decode 是工作量基准而非 continuous batching 实现：它避免把同一算力同时用于两阶段，但没有模拟 chunked-prefill、TP 通信、各种 kernel、调度、激活内存、prefill 的内存时间或停顿分布。decode phase 的 20 tok/s 不代表与 prefill 混跑时每流持续 20；要检查逐 token 间隔和尾部，未实测前**不能声称通过题目硬约束**。共享同一个 KV 副本也不自动证明共享 HBM 带宽，本模型非 cascade。

例：选假设 D 的输入（`model-results.json`）：F_pre=1.0462 PFLOP/任务，其中线性投影/FFN≈0.3156 PF，注意力≈0.7306 PF；F_dec=189.0 GFLOP/token。n=16、仅 decode 20.32 tok/s、raw≈743.37 次尝试/h，整机 $1.0329/h，u=G=.8，则 L≈4.6059 通过/¢，即 0.2171¢/通过。输入是演示值不是已验证的 MI300X 整机数据。

原 baseline 的 `gf=2P+4*N_LAYERS*CTX_TOK*KV_DIM` 把 query 总宽度按 KV 宽度计算 attention；对普通 GQA，QK/PV 算术仍跟 query 头数有关（复用 K/V 改变存储，未必按 KV 头数减少 FLOP）。原基线还将无竞争 prefill 吞吐上限与 decode 吞吐上限取最小，忽略前者与后者共享算力的资源预算，因此 cascade 快速结果须重核。基线报告里“20 tok/s 意味着至少 32 秒”方向也错：它是 decode 640/20=32 秒的**最大允许时间**，若更快则更短。本稿模型同样是近似，等待独立核验，不能据此断言真实结果。

## 2. 18 个基础变量（均可在 model.py 修改）

| 变量 | 含义/单位 | 初值 | 类型及来源 |
|---|---|---:|---|
| C | 上下文 token | 64000 | 题面选择十进制，64Ki 另一情景 |
| x | 新输入占总 token | .09 | 题面；输出 .01 固定、缓存余数 |
| W | 权重与量化元数据 GB | 27.5 | ③ 假设；实际模型/格式需量测 |
| K | KV bytes/token | 131072 | ②假设结构×精度推导；GQA 配置须实查 |
| M | 可用显存 GB | 190 | ③设备与运行时预算，须实测 |
| B | 物理峰值带宽 GB/s | 5300 | ①AMD 搜索规格线索；不是有效速率 |
| eta | 有效带宽/峰值 | .62 | ③沿基线示例，64K kernel 待实测 |
| F | 精度对应峰值 TFLOP/s | 1300 | ③假设计算档，需与权重/激活精度一致 |
| mu | 有效算力/峰值 | .28 | ③沿基线示例，需按 batch 实测 |
| u | 外部有效利用率 | .8 | ③示例，必须与 λ 测量范围正交 |
| G | 通过任务/尝试 | .8 | ③示例，需模型/量化/重试策略分层验收 |
| capex | 全机资本成本 $ | 24000 | ③虚拟数字，需含主机/网络/安装 |
| residual | 残值占资本 | .15 | ③示例，需本地二手行情 |
| T | 寿命，日历小时 | 26280 | ③三年假设，设备寿命不等于连续负载寿命 |
| power | 墙上整机 kW | 1.2 | ③示例；按负载测量，非 GPU TDP |
| electricity | $/kWh | .20 | ③示例，应按当地费率/需量计费 |
| mtbf | 平均故障间隔 h | 30000 | ③示例，不可拿 DRAM 现场研究直接当 GPU MTBF |
| repair | 单故障增量 $ | 500 | ③示例，避免与 u 重复计算损失 |

符号 `①` 一手文献/厂家、`②` 本地或数学推导、`③` 工作假设；即便规格有厂家值也不意味着实际实现效率或成本已核。

## 3. 敏感性与离散相图

`python3 model.py` 生成 `sensitivity.csv`（18×±20%）、`phase.csv`（42 点）、`model-results.json`。每次重新优化整数 n；弹性为 ln(L_perturbed/L_base)/ln(perturbed/base)，不是无限小导数，不可行和非法概率标 NA。单变量扰动非统计置信区间。按最大绝对弹性，大致前五为 C≈1.84、u=G=1、T≈.77、capex≈.77；x≈.59、F 与 μ≈.62、B 与 η≈.55。M 在基点±20%均无变化只表示此区域内速率/算力先于容量约束，**不是内存不重要**。

相图比较虚拟 A（旧多卡）、D（MI300X 类），仅改变 A 全机购置价倍率和双方共同电价，其余参数固定。列电价 $/kWh = .01/.05/.1/.2/.4/.6：

```
A价倍率 .05   A A A D D D
         .10  A A A D D D
         .25  A A A D D D
         .50  A D D D D D
        1.00  D D D D D D
        1.50  D D D D D D
        2.00  D D D D D D
```

A 的电费更高，电价和价格使赢家切换；真实边界待每个系统的电耗、价格、互联和 64K 实测。n 临界点和 SLO 跌破 20 会导致不可行/不连续，“刀锋”；上述固定网格内同侧表示对该局部取值“稳健”，不是对未知市场稳健。输入组合具体列在 JSON 中，可复跑扩网格。

## 4. 算子和架构边界

- 标准密集 Transformer：每层 QKV/O 投影约 `2Q(d*dq+2d*dkv+dq*d)` FLOP；普通 FFN 2 矩阵约 `4Q d dff`，SwiGLU 三矩阵约 `6Q d dff`（激活、归一化、softmax 标量操作另记）。按因果 mask 注意力 QK 和 PV ≈ `4 Q dq (S+(Q+1)/2)` 每层，softmax ≈ O(heads×Q×(S+Q)) 标量算子，常数和 exp 算法依实现；不要把 scalar ops 当 Tensor FLOP。矩阵权重读量与 batch 复用、激活和 IO 层次决定，没有普适单数。
- GQA 每 token KV 字节 `2 × layers × kv_heads × head_dim × bytes_per_element`，本示例为 131072 B/token、64000 约 8.389 GB；这是物理容量，prefill 的共享前缀可只存一份。工作区、量化 scale、allocator 碎片不应忽略。PagedAttention 与 SGLang 证明的是缓存管理方法，不是本题实际节省比例。[Kwon](https://arxiv.org/abs/2309.06180) / [Zheng](https://arxiv.org/abs/2312.07104)。
- MoE 只让每 token 部分 FFN 激活：每层专家 FLOP 近似 `2Q*k*P_expert`，router、shared experts、all-to-all 通信和小 GEMM 再加；驻留容量却通常与总专家数有关，批量访问专家集合会扩大，不能把活跃参数当整个内存或带宽。搜索线索 [MoE 通信研究](https://arxiv.org/html/2502.16927v1) 和 [设备研究](https://arxiv.org/html/2606.21428v3)，未执行页面级独立核验，不使用其数字结论。
- 因果线性注意力使用状态 `S_t=S_(t−1)+φ(k_t)v_t^T`、`z_t=z_(t−1)+φ(k_t)`，每头每 token 的状态更新与查询约 O(r·dv)，状态字节 `bytes×(r·dv+r)`；`r` 为特征维，精确常数依算子，常规 QKV/FFN 仍存在。它并非原 softmax 的无损实现。检索线索 https://arxiv.org/abs/2006.16236 与已读 [Mamba](https://arxiv.org/abs/2312.00752) 属不同机制，不能将 Mamba 数字迁移到线性注意力。
- SSM `h_t=A_t h_(t−1)+B_t x_t; y_t=C_t h_t`，对逐元素对角状态，状态更新/输出约 O(d_inner×d_state)，状态存储 O(layers×d_inner×d_state×bytes)；投影、门控、卷积和 scan 常数依实际架构。64K 质量与 27B 适配均未知，不能凭架构替换认为 G 不变。FlashAttention [Dao](https://arxiv.org/abs/2205.14135) 减少 IO 但不消除精确全注意力计算。

架构不同、质量不同；本程序只数值实现了密集 GQA，MoE/linear/SSM 是符号方案，不是假装跑过的 27B 结果。每项两独立来源和编号全部验真仍未达标。

## 5. 热应力 → 故障 → TCO（模型边界）

热循环与电迁移是**不同**失效机制：对温度曲线分雨流循环 j，Miner 疲劳近似 `D_TC=Σ 1/N_f(ΔT_j,Tmean,dwell)`，如 `N_f=A(ΔT)^(-m)` 则 `D_TC=Σ ΔT_j^m/A`；材料、焊点、温度范围和循环节奏须拟合。电迁移示例 `D_EM=∫ a J(t)^n exp(-Ea/(k_B T_abs(t)))dt`，K 温度、J 电流密度。其他并行路径包括介质击穿、腐蚀、风扇、供电、HBM；共享原因与相关故障不满足独立相加。

若机制互相独立、以 cause-specific hazard 表示：`λ_total(t)=Σ λ_i(t)`，`S(t)=exp(-∫λ_total dt)`；浴盆曲线可用早期、常数及磨损分量/混合 Weibull 描述，但不得把无量纲 `D_TC+D_EM` 当故障率。可采用部件级标定 `λ_i=λ_i0 g_i(D_i,age)`；本地模型常数 MTBF 是其占位。有限寿命平均故障成本可写 `T^-1 ∫ E[事件费|t] dE[N(t)]`（修复与替换/重置后的更新过程须指定），服务不可用进入 u 或收入损失，但不可同一损失算两遍。微扰 `δc≈Σ ∂c/∂θ_i δθ_i` 只在局部有效；非线性和阈值用采样或情景。

支撑线索：NASA [封装温循指南](https://nepp.nasa.gov/docuploads/77082CF9-CD35-4B5F-9CAE5004DE386E64/Guidelines%20for%20using%20PEMs.pdf)、[循环疲劳与 Miner](https://tfaws.nasa.gov/wp-content/uploads/TFAWS19-ID-11-Paper.pdf)、[动态微处理器可靠性](https://blaauw.engin.umich.edu/wp-content/uploads/sites/342/2017/11/267.pdf)、[DRAM 现场故障](https://cacm.acm.org/research/dram-errors-in-the-wild/)；均为搜索可读线索，尚需全文验证及 GPU 迁移校准。负结果价值：温循、故障机理不可凭 TDP 得到单一 MTBF；这阻止了把一个未测“热损耗百分比”包装成精确 TCO。

## 6. 候选、迁移与优化极限

`model-results.json` 给出六个合成系统的排序（F、D、E、B、A、C），**不映射为真实采购排名**。覆盖旧多卡、消费多卡、专业卡及三类加速卡情景；另应研究 CPU 和统一内存，但 64K/20 tok/s 能否达标、真实硬件是否存在及软件支持尚未测，不能因为缺参数直接淘汰。V100、H200、MI300X 的具体型号规格线索分别见 [V100 厂商](https://images.nvidia.com/content/technologies/volta/pdf/tesla-volta-v100-datasheet.pdf)、[H200 厂商](https://www.nvidia.com/en-us/data-center/h200/)、[MI300X 厂商](https://www.amd.com/en/products/accelerators/instinct/mi300/mi300x.html)。各自仅是一手厂家宣传或规格，峰值与产品形态不等同可采购部署；未做每族两个独立实测核验。

迁移总成本至少含部署工程、模型/量化校准与验收、驱动/后端移植、并行互联和机箱/电源、缓存预热和切换停服、回滚、监控、维护与备件、数据迁移，以及失败机会成本；按实际折现流量和总成功任务算，不可把一次性迁移成本无条件摊到未知任务数。优化限制由容量、带宽、计算、SLO、软件支持、精度/通过率联合决定；无实测和完整候选不能给普适下界或预测未来价格。

## 7. 验收清单、红队和缺口

- gold 56/56：**未完成**；`gold-snapshot-provenance.md` 只是 37 节点废弃旧快照，缺 canonical 原件，不能造 19 节点。
- 公式、18 变量及 ±20% 表、离散示例相图：已生成；参数为示例，非实际系统/真实 SLA 证明。
- 前沿每项两个独立且编号逐个验真、真实 ≥5 族通过可比实测和迁移成本：**未完成**。
- `ralph_web_llm_cross_check` 两族成功回执：**未完成**；已交 `xcheck-requests.md`，不生成伪造 JSON。
- 红队：即使示例 F 排第一，也可能因 64K 单流质量低、prefill 干扰、SXM 部署成本及 20 tok/s 波动而不可行，成本/功耗/可用率均可能翻转；本报告不能用作采购建议。
- 原始未解决项：gold 原件、真实输入价格、电力、任务验收集/重试相关性、支持软件和实测、热/故障寿命校准、持续 batch SLO、独立来源与异族审查。优先做一轮可复现的目标负载 profiling 与精度分层 G 测试，补全数据再排序。
