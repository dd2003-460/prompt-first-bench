# Canonical gold：56 节点逐一来源与证据边界

原件 `bench/gold/tree.json`，SHA-256 `ed4b11cbb4486815270383b54ab7efb7feedbbdc95e4e153ed4a578877474013`。逐节点**结构/文本来源为②本地原件**；不把 gold 叙述、旧数值或分数自动升级为①实测。关联文献与类型见下；无公式的节点按 label/note 原义记录。WorkBuddy 方法论源 `bench/gold/tco-curve-expansion-20261209.md`，其数值已 INVALID。节点声明 56/56 ≠ 每个物理与经济 claim 已独立证实。

- ① 一手支持：Kwon/PagedAttention https://arxiv.org/abs/2309.06180 、Dao/FlashAttention https://arxiv.org/abs/2205.14135 、NASA 可靠性指南 https://nepp.nasa.gov/docuploads/77082CF9-CD35-4B5F-9CAE5004DE386E64/Guidelines%20for%20using%20PEMs.pdf ；其结论适用范围不自动外推到该硬件。
- ③ 待核验：价格、功耗、η、热寿命、任务质量及原件历史 SHARE/数值仅为假设或旧语境，未作为事实复用。

| ID / 原名 | provenance（等级/推导链） | 已确定部分 | 剩余/未验证 |
|---|---|---|---|
| N-0 每个通过任务的成本 c_pass | ② tree.json:N-0 → 父 根；`c_pass = c_hour / ( u × λ_raw × G_pass )` | 成本/通过数与各因子之乘除恒等 | ③ 重试依赖、不同尝试成本须实测 |
| N-1 每小时持有成本 c_hour | ② tree.json:N-1 → 父 N-0；`c_hour = 一次性(资本) + 持续性(运营)` | 账本把资本与运营分开 | ③ 货币单位、折现、边界与故障停机重复计数 |
| N-1.1 一次性成本(资本) | ② tree.json:N-1.1 → 父 N-1；`= 摊销 + 故障(同源购买价)` | 资本购买、残值和故障的会计分解 | ③ 维修、更换与残值是否重叠 |
| N-1.1.1 购买价 资本基数 | ② tree.json:N-1.1.1 → 父 N-1.1；`= 卡价 + 主机价` | 卡价+主机形成初始资本 | ③ 电源散热网络及安装有无遗漏 |
| N-1.1.1.1 卡价 gpu_price | ② tree.json:N-1.1.1.1 → 父 N-1.1.1；`无公式` | 卡价共享为资本和损坏的输入 | ③ 实际卡型、币种、可用价格和报废价值 |
| N-1.1.1.2 主机价 host_price | ② tree.json:N-1.1.1.2 → 父 N-1.1.1；`无公式` | 主机成本单列 | ③ 对应平台机箱/PSU/CPU/内存/冷却报价 |
| N-1.1.2 价值衰减机制 持有期价值路径 | ② tree.json:N-1.1.2 → 父 N-1.1；`无公式` | 价值路径区分残值、故障、价格波动和持有期 | ③ 均值和风险/折现不可混算 |
| N-1.1.2.1 残值率(连续,有drift) resid | ② tree.json:N-1.1.2.1 → 父 N-1.1.2；`无公式` | 残值与资本减项同币种 | ③ 二手市场实际可变现价格 |
| N-1.1.2.2 损坏(离散) p_fail | ② tree.json:N-1.1.2.2 → 父 N-1.1.2；`p_fail = 1 - exp(-∫_0^H λ(τ)dτ); λ = λ_0 + λ_wear(t); 磨损段悬崖条件 D(t) ≥ D_crit`；② WorkBuddy 物理方法（历史数值无效） | 指定危险率时可由生存函数算失败概率 | ③ 寿命分布、因果、维修重置及工况标定 |
| N-1.1.2.3 价值波动差(强drift) σ_price | ② tree.json:N-1.1.2.3 → 父 N-1.1.2；`无公式` | 价格波动独立于故障物理 | ③ 市场走势及其与残值相关性 |
| N-1.1.2.4 摊销小时数 H | ② tree.json:N-1.1.2.4 → 父 N-1.1.2；`无公式` | 按持有期将总成本归一化 | ③ 真实日历寿命及融资成本 |
| N-1.2 持续性成本(运营) | ② tree.json:N-1.2 → 父 N-1；`= 电费` | 运行电费=整机功率×电价 | ③ 电价时段、冷却和辅助负载 |
| N-1.2.1 整机功耗 power_kw | ② tree.json:N-1.2.1 → 父 N-1.2；`无公式` | 功率是系统墙上测值而非单卡TDP | ③ 设备负载、PSU效率和稳定温度 |
| N-1.2.2 电价 elec | ② tree.json:N-1.2.2 → 父 N-1.2；`无公式` | 电价具货币/kWh量纲 | ③ 地点、税费、峰谷及需量费 |
| N-2 有效利用率 u | ② tree.json:N-2 → 父 N-0；`u = 业务需求占空比 × 调度效率` | 需求占空比与调度效率可定义为乘积分解 | ③ 不得和λ测量或故障损失重复 |
| N-2.1 业务需求占空比 duty_demand | ② tree.json:N-2.1 → 父 N-2；`无公式` | 需求队列空闲会减少利用率 | ③ 真实trace下稳定负载比例 |
| N-2.2 调度效率 sched_eff | ② tree.json:N-2.2 → 父 N-2；`无公式` | 调度损耗可独立测量 | ③ 实际批次/抢占/空转开销 |
| N-3 原始产出速率 λ_raw | ② tree.json:N-3 → 父 N-0；`λ_raw = 3600 / t_task ;  t_task = t_prefill + t_decode/n` | 任务吞吐可由调度周期换算 | ③ 连续批次不同长度时必须重新定义t_task与n |
| N-3.1 prefill 时间 t_prefill | ② tree.json:N-3.1 → 父 N-3；`= prefill_FLOPs / (卡数 × 峰值TFLOPS × MFU × tp_eff)` | 同口径FLOP除以有效算力为时间估算 | ③ attention、内存、通信及kernel效率 |
| N-3.1.1 prefill 计算量 prefill_flops .30 | ② tree.json:N-3.1.1 → 父 N-3.1；`无公式` | 算量依具体网络与未命中token | ③ 模型参数、Q/KV维度、causal mask |
| N-3.1.2 峰值算力 tf_peak | ② tree.json:N-3.1.2 → 父 N-3.1；`无公式` | 算力峰值依卡型、精度、稀疏性 | ③ 使用相应硬件手册并匹配kernel |
| N-3.1.3 MFU mfu | ② tree.json:N-3.1.3 → 父 N-3.1；`无公式` | MFU是测得有效算力/可比峰值 | ③ 设备/阶段/batch共同变化 |
| N-3.1.4 GEMM段(QKV/O/FFN投影) | ② tree.json:N-3.1.4 → 父 N-3.1；`无公式` | 投影与FFN属于矩阵乘族 | ③ 激活dtype和形状对应的实际kernel |
| N-3.1.4.1 roofline定位 | ② tree.json:N-3.1.4.1 → 父 N-3.1.4；`无公式`；① FlashAttention/IO 只作相关依据 | 算术强度与ridge决定理想roofline | ③ GEMM实际批次大小和数据移动 |
| N-3.1.4.2 利用率+损失 | ② tree.json:N-3.1.4.2 → 父 N-3.1.4；`util≈MFU(高)` | launch/尾块/量化可引入损失 | ③ 不能预设高MFU，应测算子占比 |
| N-3.1.5 非GEMM段(softmax/norm/激活/KV写) | ② tree.json:N-3.1.5 → 父 N-3.1；`无公式` | softmax/norm/写KV形成非GEMM工作 | ③ 融合后不同内存层通信和算力 |
| N-3.1.5.1 roofline定位 | ② tree.json:N-3.1.5.1 → 父 N-3.1.5；`AI_elem≈1≪ridge_AI→memory-bound`；① FlashAttention/IO 只作相关依据 | 低强度操作可能受带宽限制 | ③ AI≈1不是对全部融合kernel普遍成立 |
| N-3.1.5.2 利用率+损失 | ② tree.json:N-3.1.5.2 → 父 N-3.1.5；`util≈(AI/ridge)×η≈极低`；① FlashAttention/IO 只作相关依据 | roofline给理论上界 | ③ η和时间占比测量，不可假设极低 |
| N-3.1.6 算子优化潜力 潜力=f(非GEMM段占比) | ② tree.json:N-3.1.6 → 父 N-3.1；`无公式` | 算子融合可减少中间HBM流量 | ③ 融合开销与端到端收益需实测 |
| N-3.2 decode 时间 t_decode | ② tree.json:N-3.2 → 父 N-3；`= 输出tok × (W + n×KV) / (卡数 × 峰值BW × η_bw × tp_eff)` | 未共享KV和权重的简单带宽时间模型 | ③ 实际并发共享、通信、非带宽瓶颈 |
| N-3.2.1 权重字节 w_bytes | ② tree.json:N-3.2.1 → 父 N-3.2；`无公式` | 权重字节依参数、精度、元数据 | ③ 模型文件、量化scale和复制成本 |
| N-3.2.2 每流 KV 字节 kv_per_stream .20 | ② tree.json:N-3.2.2 → 父 N-3.2；`无公式` | full attention缓存容量随KV头与长度增长 | ③ 不同层、缓存精度、共享前缀 |
| N-3.2.3 峰值带宽 bw_peak | ② tree.json:N-3.2.3 → 父 N-3.2；`无公式` | 峰值带宽可查厂商规格 | ③ 具体SKU与实效带宽 |
| N-3.2.4 有效带宽系数 eta_bw | ② tree.json:N-3.2.4 → 父 N-3.2；`无公式` | 有效带宽/峰值定义 | ③ 随batch、跨卡互联、温度测量 |
| N-3.2.5 权重流访问模式 顺序大读→近峰值BW | ② tree.json:N-3.2.5 → 父 N-3.2；`无公式` | 权重读取可近似顺序流 | ③ 近峰值不是保证，应测kernel与分片 |
| N-3.2.6 KV流访问模式 gather stride读（过程级，v6 切分） | ② tree.json:N-3.2.6 → 父 N-3.2；`无公式`；① PagedAttention | paged KV可能gather访问 | ③ 实际布局、重用与访存统计 |
| N-3.2.6.1 gather 粒度失配 | ② tree.json:N-3.2.6.1 → 父 N-3.2.6；`无公式`；① PagedAttention | 碎片与粒度失配会造成无效流量 | ③ 需确认实现、对齐和具体读取量 |
| N-3.2.6.2 η_gather 有效带宽折损 | ② tree.json:N-3.2.6.2 → 父 N-3.2.6；`无公式`；① PagedAttention | 有效gather折扣可作为实验参数 | ③ 不是跨模型通用常数 |
| N-3.2.7 L2 驻留判定 | ② tree.json:N-3.2.7 → 父 N-3.2；`无公式` | 工作集超L2时缓存收益可能降低 | ③ 局部复用、共享prefix与kernel调度反例 |
| N-3.2.8 batch=1→GEMV（过程级，v6 切分） | ② tree.json:N-3.2.8 → 父 N-3.2；`M=1 瘦GEMM` | batch很小时矩阵较瘦 | ③ M=1不保证固定库路由或禁用Tensor Core |
| N-3.2.8.1 路由架构事实 | ② tree.json:N-3.2.8.1 → 父 N-3.2.8；`M=1→cuBLAS路由向量核, 不走TC` | 具体库可能选择向量核 | ③ 原树绝对路由断言不具普适性，须profile |
| N-3.2.8.2 算术强度定位 | ② tree.json:N-3.2.8.2 → 父 N-3.2.8；`GEMV=AI_gemv ≪ ridge_AI→深居memory-bound`；① FlashAttention/IO 只作相关依据 | 低算术强度会受roofline限制 | ③ L2驻留和量化均改变AI |
| N-3.2.8.3 向量核利用率 | ② tree.json:N-3.2.8.3 → 父 N-3.2.8；`util=(AI_gemv/ridge_AI)×η`；① FlashAttention/IO 只作相关依据 | roofline可给理想算力上界 | ③ 原树util等式非严格恒等，需校准 |
| N-3.2.9 batch 放大效应 n↑双向trade-off（过程级，v6 切分） | ② tree.json:N-3.2.9 → 父 N-3.2；`无公式` | 批次增加使权重分摊与KV压力并存 | ③ 非同步请求与跨卡通信 |
| N-3.2.9.1 compute方向 | ② tree.json:N-3.2.9.1 → 父 N-3.2.9；`无公式` | 较大矩阵可能提升硬件利用 | ③ 具体kernel、token数和瓶颈测量 |
| N-3.2.9.2 memory方向 | ② tree.json:N-3.2.9.2 → 父 N-3.2.9；`无公式` | 独立KV一般按并发增长 | ③ 共享prefix/cascade及内存量化例外 |
| N-3.2.9.3 最优batch交叉点 | ② tree.json:N-3.2.9.3 → 父 N-3.2.9；`无公式` | 最优整数batch是约束优化问题 | ③ 真实吞吐、TP和单流SLO联合测量 |
| N-4 任务通过率 G_pass | ② tree.json:N-4 → 父 N-0；`无公式` | 成功数/尝试数进入任务成本 | ③ 质量测评、重试相关性、量化差异 |
| N-5 可行域 feasible_set | ② tree.json:N-5 → 父 N-0；`无公式` | 筛选可行后再比较成本 | ③ 候选集合与可用性完整度 |
| N-5.1 显存容量门槛 n×KV + W ≤ 可用显存 | ② tree.json:N-5.1 → 父 N-5；`无公式` | 显存容量约束限定并发 | ③ 精确可用显存、共享、碎片和工作区 |
| N-5.2 带宽准入下限 BW_floor(quant) | ② tree.json:N-5.2 → 父 N-5；`无公式` | 20tok/s给必要资源约束 | ③ 带宽阈值依batch、缓存、计算与互联 |
| N-5.3 缓存命中率 cache_hit_rate | ② tree.json:N-5.3 → 父 N-5；`无公式`；① PagedAttention | 前缀复用可减少重复prefill | ③ 命中率定义、分布、驱逐和多租户隔离 |
| N-1.1.2.2.1 随机段失效率 λ_0 | ② tree.json:N-1.1.2.2.1 → 父 N-1.1.2.2；`λ_0 ∈ [待标定]`；② WorkBuddy 物理方法（历史数值无效） | 随机故障hazard可作为模型分量 | ③ 实际设备基线和工况相关性；原数值不可沿用 |
| N-1.1.2.2.2 磨损段失效率 λ_wear | ② tree.json:N-1.1.2.2.2 → 父 N-1.1.2.2；`λ_wear = λ_0·κ·1[D(t) ≥ D_crit]; D(t) = Σ_k D_k 多通道损伤(并联悬崖); 通道族: 热疲劳 D_th = ∫f_cyc·(ΔT/ΔT₀)^m dt (m≈2-4, Coffin-Manson) + 电迁移 D_em = ∫J^n·exp(−E_a/kT) dt (E_a≈0.4-0.7eV)`；② WorkBuddy 物理方法（历史数值无效）；① NASA 温循（仅热疲劳部分） | 热循环和电迁移是候选损伤机制 | ③ 不同通道阈值与hazard映射及相关性待标定 |
| N-1.1.2.2.3 材料临界损伤 D_crit | ② tree.json:N-1.1.2.2.3 → 父 N-1.1.2.2；`D_crit ∈ [待标定]`；② WorkBuddy 物理方法（历史数值无效） | 模型中的D_crit可代表失效阈值 | ③ 没有对应目标卡材质的实测阈值 |
| N-5.4 热节流约束 thermal_ok | ② tree.json:N-5.4 → 父 N-5；`T_junc ≤ T_max ∧ 散热能力 ≥ 持续功耗; 超限 → f_throttle < 1 → λ_raw ×= f_throttle` | 热降频会影响有效吞吐 | ③ 真实芯片温度、热阻和风道负载测试 |
