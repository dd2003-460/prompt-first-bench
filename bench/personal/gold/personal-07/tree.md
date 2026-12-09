# 2026-12-09: 值层字段补全 (constant_of/contradiction_status/pending_verify, 对标 Q1 schema)
# origin: ai · 2026-12-09 · personal-07 gold 树（笔记本：27B 推理吞吐+便携效用/总拥有成本）· 29 节点 / 深度 2 / 22 叶子 · 初版 gold，待 D 修正
# 条件来源：conditions.json laptop（strong，11 条信号 C1-C11）→ 约束层 leaf C 引用 conditions.json；未给定项为 leaf A#
# 节点数说明：任务卡口径一级分项展开后结构下限≈29 节点，超出 18-22 软指引；取满足验收硬指标（约束层≥5 + 候选≥4）的最小形态

```
N-0  决策效率  U = (α·norm(T_tok) + (1-α)·norm(U_port)) / TCO              div
│    T_tok=27B 推理 tok/s, U_port=便携效用, TCO=总拥有成本; α 由 A2 定
├─ N-1  性能（27B 推理 tok/s，decode 带宽瓶颈）                            mul
│  ├─ N-1.1  内存带宽（解码 tok/s ∝ 带宽/权重字节数）  M 系 273-546 GB/s  leaf S-a
│  ├─ N-1.2  统一内存容量（27B 装载上限）  24-128 GB  leaf S-a
│  └─ N-1.3  量化档位（INT4/FP8/FP16 显存占用定可行档）  leaf S-a
├─ N-2  成本 TCO = 购价 + 配件 + 能耗 − 残值                                add
│  ├─ N-2.1  购价（整机/裸机+内存）  MBP ¥1.5万-6万 / Win 机 ¥0.8万-2万  leaf S-a
│  └─ N-2.2  配件+能耗−残值摊销  leaf B1
├─ N-3  效用                                                                        add
│  ├─ N-3.1  便携效用 U_port  [0,10]  leaf B2
│  ├─ N-3.2  双机协同效用（macOS+Win 互补负载）  [0,10]  leaf B3
│  └─ N-3.3  键盘手感（机械键盘 ¥1000-2000, 75%/65%）  leaf C
├─ N-4  约束（现有条件，source: conditions.json）                    constraint
│  ├─ N-4.1  双机现状（C1/C5/C7）  leaf C
│  ├─ N-4.2  扩展路线偏好（C2/C9）  leaf C
│  ├─ N-4.3  采购原则（C3）  leaf C
│  ├─ N-4.4  V100 评估史与 CUDA 限制（C8）  leaf C
│  └─ N-4.5  使用场景（C6/C10）  leaf C
├─ N-5  假设层                                                        constraint
│  ├─ N-5.1  预算上限  leaf A1
│  ├─ N-5.2  便携权重  leaf A2
│  ├─ N-5.3  使用年限  leaf A3
│  └─ N-5.4  内存容量下限  leaf A4
└─ N-6  候选集                                                                    enum
   ├─ N-6.1  MacBook Pro M 系列各档  leaf S-a
   ├─ N-6.2  Win 笔记本 + 雷电 eGPU  leaf S-a
   ├─ N-6.3  台式机 + 便携屏  leaf S-a
   ├─ N-6.4  二手 V100 路线  leaf S-a
   └─ N-6.5  维持现有双机（baseline, 零新增采购）  leaf S-a
```

**图例**　`leaf S-a` 公开可查（区间为量级估计）｜`leaf B#` 黑盒（见表）｜`leaf C` 既定条件（source: conditions.json）｜`leaf A#` 假设（见表，带翻转条件）

## S-a 查询路径
| 节点 | 查询路径 |
|---|---|
| N-1.1/N-1.2 | Apple 官网 M 系列芯片规格页（带宽/统一内存档位）；NVIDIA 数据中心规格页（V100） |
| N-1.3 | MLX/GGUF 社区量化基准（27B 各档权重大小+KV 余量表） |
| N-2.1/N-6.1..6.4 | Apple Store/京东官旗标价；显卡坞（Sonnet 等）官旗；闲鱼二手 V100 成交价 |
| N-6.5 | 本机实测 tok/s（现有 MBP/Win 机, C5/C7 直接可测） |
| N-3.3 | 京东/天猫客制化键盘品牌店（C11 预算带内 75%/65% 布局） |

## 黑盒表（3）
| # | 参数 | 区间 | 为什么黑盒 | 测法 |
|---|---|---|---|---|
| B1 | 配件+能耗−残值摊销 | 显卡坞 ¥3k-8k；能耗 [50,150]W；残值率 [10%,40%] | 残值随代际/市场波动无闭式 | 三年期折旧表 + 二手行情季度跟踪 |
| B2 | 便携效用 U_port | [0,10] | 主观（重量/续航/移动办公场景） | 出行日数×场景自评量表 |
| B3 | 双机协同效用 | [0,10] | 负载分配方式未定（哪台跑 27B/Agent 分工） | 双机分工方案枚举 + 周负载日志 |

## 条件表（约束层，source: conditions.json）
| 节点 | 转述 |
|---|---|
| N-4.1 | C1 双机 macOS+Win 编程负载；C5 持有 MacBook Pro；C7 另有 Windows 笔记本作主机（配显卡坞方案） |
| N-4.2 | C2 Win 笔记本+雷电 eGPU 显卡坞（强卡二次利用）；C9 探索多槽主板+显卡坞并发、Win 端设备连接/API 分发 |
| N-4.3 | C3 性价比优先、不买整机（内存贵）、关注 pro6000 及以下档位 |
| N-4.4 | C8 曾评估单卡 PCIe V100(~¥1000)+显卡坞带电源(~¥600)，后被指出 Mac eGPU 不支持 CUDA |
| N-4.5 | C6 日常在 Mac 跑本地 Agent 系统；C10 本地 27B/35B 级模型推理硬件选型（多次发起完整调研 goal） |

## 假设表（4）
| # | 假设 | 内容/依据 | 翻转条件 |
|---|---|---|---|
| A1 | 预算上限 | 假设总预算 ¥1.5万-2万（income=null 中性先验，C3 性价比导向） | <¥1万 → MBP M-Max 与 eGPU 路线出局，top1 倾向二手 V100 路线 |
| A2 | 便携权重 | 假设 α 偏性能（w_port≈0.2，C10 定点推理场景为主；供电/充电条件敏感于此） | 每周移动办公 >3 天 → 台式/eGPU 出局，top1 翻转为 MBP |
| A3 | 使用年限 | 假设 3 年折旧期（消费电子中性） | >5 年 → 残值摊销下降，购价差缩小，残值率假设敏感度上升 |
| A4 | 内存容量下限 | 假设 ≥36GB（27B INT4 权重≈14-16GB + KV 余量，C10 27B/35B 级） | 需 FP8/35B → ≥64GB，候选集收缩至高内存档 |

**完备性**：U 可由 N-1（T_tok）/N-3（U_port）/N-2（TCO）重构，N-4/N-5 为 constraint 类，N-6 为候选枚举（enum 类，各候选代入 N-1..N-3 打分）；既定条件全部溯源 conditions.json（C1-C11 除 C11 落 N-3.3 外均在 N-4），无编造偏好；A2（便携权重）与 A1（预算）是最强翻转开关。
