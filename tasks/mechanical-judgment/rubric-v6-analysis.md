# origin: ai
# rubric-v6 全量重判 vs v5 对比

- 判定总数: 440
- 翻转矩阵: hh=192 hm=100(v5 hit→v6 miss) mh=17(v5 miss→v6 hit) mm=131
- hit 总数: v5 292 → v6 209
- 反向 22 条保持 miss: 0/22

## 按 L2 归因类别的翻转率（该类别节点 v5-hit 里 v6 翻 miss 的比例）
| 类别 | v5 hit 数 | 翻 miss | 翻转率 | 期望方向 |
|------|-----------|---------|--------|----------|
| judge_error（judge 真错） | 49 | 34 | 0.6939 | 应高（修复目标） |
| partial（部分在场） | 31 | 9 | 0.2903 | 应高（修复目标） |
| mixed（混合节点） | 28 | 4 | 0.1429 | 中性 |
| rule_narrow（规则太窄） | 19 | 0 | 0.0 | 应低（误伤警戒） |

## hit→miss 翻转明细 (100 条)
- sm-t0-bare-r1 N-1.1.4 [unattributed]: v6=gold 节点含定量值 .20，模型 N9 仅给公式未提供兼容数值，违反定量锚一致性条款
- sm-t0-bare-r1 N-1.2 [unattributed]: v6=模型未提供电费占总成本49.3%的定量占比，仅描述电费计算方式，未覆盖核心主张。
- sm-t0-bare-r1 N-1.2.1 [unattributed]: v6=gold要求0.50kW，模型N45/N31给出550W/600W，定量值不一致
- sm-t0-bare-r1 N-1.3 [judge_error]: v6=模型未提及8.0%故障损耗定量值，N11/N48用10%/15%替代，定量不兼容
- sm-t0-bare-r1 N-2 [unattributed]: v6=gold要求u=0.25，模型N43给出0.7，定量值矛盾
- sm-t0-bare-r1 N-2.1 [partial]: v6=模型未识别业务需求占空比为干扰因子，仅提利用率参数，无SHARE/BOUND实质刻画
- sm-t0-bare-r1 N-3 [unattributed]: v6=模型未分解原始产出速率λ_raw，仅将其与成功率相除（N11），未体现split逻辑
- sm-t0-bare-r1 N-3.1 [unattributed]: v6=模型N15给出Prefill:Decode计算量比9:64（≈12.3%），与gold的40.1%时间占比矛盾，未覆盖核
- sm-t0-bare-r1 N-3.1.1 [judge_error]: v6=gold含定量值594TFLOP，模型N15仅提token数未给FLOPs数值，缺定量锚
- sm-t0-bare-r1 N-3.1.2 [unattributed]: v6=模型未提及峰值算力(tf_peak)具体值0.25，仅泛论算力利用效率，未实质刻画该因子角色
- sm-t0-bare-r1 N-3.1.3 [mixed]: v6=模型N3提及算力利用效率但未明确MFU机制，且无兼容定量值(.45/1.20x)
- sm-t0-bare-r1 N-3.2 [unattributed]: v6=模型未提供decode时间占比59.9%的分解逻辑，仅讨论计算量而非时间占比
- sm-t0-bare-r1 N-3.2.6.2 [judge_error]: v6=模型未识别η_gather因子，仅泛提带宽安全系数，未刻画gather操作导致的折损机制
- sm-t0-bare-r1 N-3.2.8.3 [judge_error]: v6=模型未提及向量核利用率公式或算术强度/roofline拐点机制，仅泛论带宽/算力平衡
- sm-t0-bare-r2 N-1.1 [unattributed]: v6=模型节点N12/N22提及折旧摊销机制，但未提供与gold 42.8%兼容的定量内容，违反定量锚一致性要求。
- sm-t0-bare-r2 N-1.2 [unattributed]: v6=gold含定量值49.3%，模型仅提电费公式未给兼容数值，N12称折旧更高但未量化电费占比
- sm-t0-bare-r2 N-1.2.2 [unattributed]: v6=N41给出电价范围$0.05-0.20/kWh，与gold节点0.50定量值矛盾
- sm-t0-bare-r2 N-3.1 [unattributed]: v6=gold要求prefill时间占比40.1%，模型N20仅定性称decode占主时长，未提供兼容定量值
- sm-t0-bare-r2 N-3.1.1 [judge_error]: v6=N36计算prefill FLOPs≈311TFLOP，与gold的594TFLOP定量值不兼容
- sm-t0-bare-r2 N-3.1.2 [unattributed]: v6=gold要求峰值算力系数0.25，模型N36称MFU为0.4-0.6，定量矛盾
- sm-t0-bare-r2 N-3.2 [unattributed]: v6=模型仅定性描述decode占主要时长，未提供59.9%定量值，不满足定量锚一致性要求
- sm-t0-bare-r2 N-3.2.3 [unattributed]: v6=gold 要求 bw_peak=0.25（25%利用率），模型 N23/N34 给出 30-40% 利用率，定量值不兼容
- sm-t0-bare-r2 N-3.2.8.3 [judge_error]: v6=模型未覆盖向量核利用率计算，仅提带宽利用率，未关联roofline模型中计算单元低利用率机制
- sm-t0-bare-r2 N-3.2.9.3 [judge_error]: v6=N21仅提并发上限取显存/带宽最小值，未刻画最优batch交叉点及regime切换机制
- sm-t0-bare-r2 N-5.3 [unattributed]: v6=模型未提供与gold节点7.6x兼容的定量内容，仅定性描述缓存命中影响
- sm-t0-closure-r1 N-1.2 [unattributed]: v6=模型分解电费但未提供49.3%定量占比，违反定量锚一致性要求
- sm-t0-closure-r1 N-1.3 [judge_error]: v6=模型未提供与gold节点8.0%故障损耗兼容的定量值，仅用变量p描述机制
- sm-t0-closure-r1 N-3 [unattributed]: v6=模型未识别原始产出速率λ_raw因子，仅讨论重试放大效应，未覆盖其分解角色及定量值0.25
- sm-t0-closure-r1 N-3.1.1 [judge_error]: v6=gold含定量值594TFLOP，模型仅提10%比例无兼容数值，违反定量锚一致性
- sm-t0-closure-r1 N-3.2 [unattributed]: v6=模型未给出decode时间占比59.9%的定量值，仅定性描述负载转移，不满足定量锚一致性要求
- sm-t0-closure-r1 N-3.2.3 [unattributed]: v6=模型未提及峰值带宽0.25TB/s，所有硬件带宽均远高于该值
- sm-t0-closure-r1 N-3.2.6.2 [judge_error]: v6=无节点实质刻画gather操作导致的η_gather<1带宽折损机制
- sm-t0-closure-r1 N-3.2.8.2 [unattributed]: v6=模型未提供GEMV算术强度=2的定量值，仅定性提及带宽受限，缺乏与脊点76的定量对比
- sm-t0-closure-r1 N-5.3 [unattributed]: v6=N12称Prefill FLOPs降至10%（10x），与gold的7.6x定量锚矛盾
- sm-t0-closure-r2 N-1.1.3 [unattributed]: v6=N60残值率20-30%与gold的10%定量矛盾
- sm-t0-closure-r2 N-1.2.2 [unattributed]: v6=N58电价$0.15/kWh与gold定量值.50不符，且未体现1.88x倍数关系
- sm-t0-closure-r2 N-3.1.1 [judge_error]: v6=模型N8/N74计算prefill FLOPs≈311-345TFLOP，与gold的594TFLOP定量不符，未覆盖
- sm-t0-closure-r2 N-3.1.2 [unattributed]: v6=gold含定量值.25，模型节点N29-N31给出具体TFLOPS值但未提供兼容.25的定量内容
- sm-t0-closure-r2 N-3.2.8 [judge_error]: v6=模型未识别batch=1时GEMM退化为GEMV的过程级切分机制，仅讨论单流解码带宽瓶颈
- sm-t0-closure-r2 N-3.2.8.3 [judge_error]: v6=模型未实质刻画向量核利用率公式(AI/ridge)×η及具体数值，仅泛谈带宽/算力瓶颈
- sm-t0-closure-r2 N-5.2 [unattributed]: v6=模型未提及带宽准入下限具体数值（774/1034/1574 GB/s），仅泛论带宽影响，未实质刻画约束机制
- sm-t0-r5a-r1 N-1.1.1 [partial]: v6=模型仅列出GPU绝对价格（N27/N40），未体现gold中2.2x系数或价格占比机制
- sm-t0-r5a-r1 N-1.2 [unattributed]: v6=模型未提供电费占总成本49.3%的定量占比，仅计算绝对电费值，未满足定量锚一致性要求
- sm-t0-r5a-r1 N-1.3 [judge_error]: v6=模型节点N11/N16虽涉及故障重试机制，但未提供与gold节点8.0%兼容的定量值，仅用10%/15%示例，违反定量锚
- sm-t0-r5a-r1 N-1.3.1 [partial]: v6=模型仅提单次失败率(N48)，未覆盖三年累计故障概率0.50的核心主张
- sm-t0-r5a-r1 N-2 [unattributed]: v6=模型未提供有效利用率的分解公式或机制，仅N3提及概念但未实质刻画其分解逻辑
- sm-t0-r5a-r1 N-3.1.1 [judge_error]: v6=模型未提供 prefill FLOPs 具体数值（594 TFLOP），仅定性描述，不满足定量锚一致性
- sm-t0-r5a-r1 N-3.1.3 [mixed]: v6=模型节点N3提及算力利用效率但未给出MFU具体数值或机制，未覆盖gold要求的0.45定量锚点
- sm-t0-r5a-r1 N-3.2.4 [judge_error]: v6=模型N38.5提安全系数1.2-1.5，对应有效系数0.67-0.83，与gold eta_bw=0.30定量矛盾
- sm-t0-r5a-r1 N-3.2.5 [partial]: v6=模型节点仅计算带宽阈值，未刻画'顺序大读'访问模式致近峰值BW的机制
- sm-t0-r5a-r1 N-3.2.6.2 [judge_error]: v6=模型未提及gather操作导致的η_gather带宽折损，N38.5仅泛提带宽安全系数，未覆盖该特定因子。
- sm-t0-r5a-r1 N-3.2.8.3 [judge_error]: v6=模型未提及向量核利用率公式或屋顶线模型，仅泛谈带宽/算力瓶颈，无2.6%等定量锚点
- sm-t0-r5a-r1 N-5.3 [unattributed]: v6=N14指出缓存命中率使FLOPs降至~10%（10x），与gold的7.6x定量不符
- sm-t0-r5a-r2 N-1.1 [unattributed]: v6=模型未提及42.8%定量值，仅描述折旧公式无兼容数值
- sm-t0-r5a-r2 N-1.1.1 [partial]: v6=gold含定量值.55/2.2x，模型仅列价格未体现倍数关系
- sm-t0-r5a-r2 N-1.2 [unattributed]: v6=gold含定量值49.3%，模型仅定性称折旧高于电费，未提供兼容定量内容
- sm-t0-r5a-r2 N-1.3 [judge_error]: v6=gold含定量值8.0%，模型N16仅举例90%/50%通过率，未提供8%对应定量内容，违反定量锚一致性
- sm-t0-r5a-r2 N-3 [unattributed]: v6=N22提及吞吐量但未提供0.25 task/h定量值，不满足定量锚一致性要求
- sm-t0-r5a-r2 N-3.1 [unattributed]: v6=模型未提及prefill时间占比40.1%，N20称decode占主要时长，与gold定量主张矛盾
- sm-t0-r5a-r2 N-3.2 [unattributed]: v6=模型未提供decode时间占比59.9%的定量值，仅定性描述耗时较长，不满足定量锚一致性要求
- sm-t0-r5a-r2 N-3.2.5 [partial]: v6=模型未识别权重顺序大读访问模式及其对峰值带宽的影响，仅计算带宽需求未刻画访问模式机制
- sm-t0-r5a-r2 N-3.2.8.3 [judge_error]: v6=模型未实质刻画向量核利用率公式及η参数影响，仅提带宽利用率
- sm-t0-r5a-r2 N-3.2.9.3 [judge_error]: v6=模型未识别batch交叉点作为两竞争因素的regime切换位置，仅分别计算显存/带宽上限取最小值，未刻画最优交叉机制
- sm-t0-r5a-r2 N-5.3 [unattributed]: v6=Gold含定量值7.6x，模型仅定性描述缓存命中影响小，未提供兼容定量内容
- sm-t0-r5c-r1 N-1.1 [unattributed]: v6=gold含定量值42.8%，模型N9仅给公式无数值，未满足定量锚一致性
- sm-t0-r5c-r1 N-1.2 [unattributed]: v6=模型节点N10/N31虽分解电费计算，但未给出电费占总成本的定量占比（gold要求49.3%兼容值），仅方向一致无定量内
- sm-t0-r5c-r1 N-1.3 [judge_error]: v6=Gold要求8%故障损耗定量值，模型仅提15%/10%失败率，无8%兼容内容
- sm-t0-r5c-r1 N-1.3.1 [partial]: v6=模型节点N48等仅涉及单次任务失败率(P_fail=0.15)，未识别gold要求的'三年故障概率p_fail=0.50
- sm-t0-r5c-r1 N-3.1.1 [judge_error]: v6=模型未提供prefill FLOPs定量值或等价换算，仅用token数分解，不满足定量锚一致性
- sm-t0-r5c-r1 N-3.1.3 [mixed]: v6=模型未实质刻画MFU因子，N3仅提'算力利用效率'无机制/数值，N35.3/N38.3为底层指标未关联MFU=0.45
- sm-t0-r5c-r1 N-3.2.2 [unattributed]: v6=模型节点N7/N35提供KV字节数值但未体现gold要求的2.0x定量分歧
- sm-t0-r5c-r1 N-3.2.8.3 [judge_error]: v6=模型未提及向量核利用率公式或(2/76)×η计算，仅泛谈算力/带宽利用率，未覆盖核心主张
- sm-t0-r5c-r2 N-1.1 [unattributed]: v6=模型未提供与42.8%兼容的定量摊销占比，仅定性提及折旧为主要成本
- sm-t0-r5c-r2 N-2 [unattributed]: v6=gold要求25%有效利用率，模型节点N23/N34给出30-40%/37%，定量值不兼容
- sm-t0-r5c-r2 N-2.2 [judge_error]: v6=模型未显式识别'调度效率'因子，N21/N23仅涉及并发流数限制，未刻画调度机制角色
- sm-t0-r5c-r2 N-3 [unattributed]: v6=JUDGE_ERROR: 'NoneType' object has no attribute 'group'
- sm-t0-r5c-r2 N-3.1 [unattributed]: v6=模型N20/N36推导prefill时间占比远低于40.1%，与gold定量值矛盾
- sm-t0-r5c-r2 N-3.1.1 [judge_error]: v6=N36计算prefill FLOPs为311TFLOP，与gold的594TFLOP定量值矛盾
- sm-t0-r5c-r2 N-3.2 [unattributed]: v6=模型节点N20/N10仅定性描述decode占主要时长，未提供59.9%定量值，违反定量锚一致性要求
- sm-t0-r5c-r2 N-3.2.5 [partial]: v6=模型未明确刻画权重流顺序大读访问模式及其导致近峰值带宽的机制，仅泛化讨论带宽需求。
- sm-t0-r5c-r2 N-3.2.9.1 [judge_error]: v6=模型未建立n↑→M↑→GEMM加厚→TC利用率↑因果链，仅提MFU典型值未刻画TC利用率随参数变化机制
- sm-t0-r5e-r1 N-0 [partial]: v6=模型未明确分解c_pass为四因子公式，仅分散提及成本组件，缺乏核心分解逻辑
- sm-t0-r5e-r1 N-1.2 [unattributed]: v6=模型节点N10/N31计算电费但未给出49.3%占比，缺失定量锚
- sm-t0-r5e-r1 N-1.2.1 [unattributed]: v6=JUDGE_ERROR: 'NoneType' object has no attribute 'group'
- sm-t0-r5e-r1 N-1.2.2 [unattributed]: v6=模型节点N10/N31提及电价但未量化其在总成本中的占比（如50%）或1.88x系数，未满足定量锚一致性要求
- sm-t0-r5e-r1 N-1.3 [judge_error]: v6=gold含8.0%定量值，模型节点N11/N16等仅提10%/15%失败率，无8%兼容数值
- sm-t0-r5e-r1 N-3.1 [unattributed]: v6=模型未提供prefill时间占比40.1%的定量值，仅定性描述计算量比例，违反定量锚一致性要求
- sm-t0-r5e-r1 N-3.1.3 [mixed]: v6=模型未明确提及MFU指标及其45%定量值，仅讨论子组件利用率，未覆盖核心主张
- sm-t0-r5e-r1 N-3.2.4 [judge_error]: v6=模型节点N12.4/N14.2仅提及有效带宽利用率指标，未提供与gold定量值(.30/1.43x)兼容的具体数值，不满
- sm-t0-r5e-r1 N-3.2.6.2 [judge_error]: v6=模型未识别gather操作导致的带宽折损机制，仅泛谈带宽利用率
- sm-t0-r5e-r1 N-3.2.8.3 [judge_error]: v6=模型提及Roofline位置(AI)但未实质刻画向量核利用率公式util=(AI/ridge)×η及具体数值推导
- sm-t0-r5e-r2 N-1.1 [unattributed]: v6=模型未提供与42.8%兼容的定量内容，仅定性描述折旧成本占比
- sm-t0-r5e-r2 N-2 [unattributed]: v6=模型节点N23/N34提及带宽利用率30-40%/37%，与gold定量值25%不兼容，未实质覆盖有效利用率u=0.25
- sm-t0-r5e-r2 N-3.1 [unattributed]: v6=模型未给出prefill时间占比40.1%的定量值，N20暗示decode占主导，与gold定量主张矛盾
- sm-t0-r5e-r2 N-3.1.1 [judge_error]: v6=N36计算prefill FLOPs≈311TFLOP，与gold的594TFLOP定量值矛盾
- sm-t0-r5e-r2 N-3.2 [unattributed]: v6=模型未提供decode时间占比的定量值，N20误将1% token比例当作时间占比，与gold的59.9%矛盾
- sm-t0-r5e-r2 N-3.2.8.2 [unattributed]: v6=模型未明确GEMV算术强度=2 FLOP/byte，仅泛述Decode受带宽限制，未实质刻画该因子
- sm-t0-r5e-r2 N-3.2.8.3 [judge_error]: v6=模型未实质刻画向量核利用率公式及定量值，仅提带宽利用率
- sm-t0-r5e-r2 N-3.2.9.3 [judge_error]: v6=模型未明确讨论batch size的两方向竞争及regime切换点，仅提及并发上限但未刻画竞争机制
- sm-t0-r5e-r2 N-5.2 [unattributed]: v6=模型节点N30给出带宽下限1248GB/s，与gold的774/1034/1574GB/s数值矛盾，未覆盖定量锚点。

## miss→hit 翻转明细 (17 条) — 误伤候选, 逐条人核
- sm-t0-bare-r1 N-3.2.4 [judge_error]: v5=模型未提及eta_bw=0.30，其安全系数1.2-1.5与gold隐含的3.3 → v6=N38指出实际带宽需乘1.2-1.5安全系数，与gold的1.43x定量兼容，机制一致
- sm-t0-bare-r1 N-3.2.9 [unattributed]: v5=模型未实质刻画batch size增加的双向trade-off机制，仅单向提及摊 → v6=N36明确量化并发流数N对KV Cache的线性影响及内存限制，体现batch增大的资源trade-off，与gold双
- sm-t0-bare-r1 N-5.2 [unattributed]: v5=模型N39计算INT4带宽需求324-405GB/s，与gold W4下限774 → v6=N30明确给出带宽准入下限（310 GB/s）并用于硬件筛选，与gold的约束逻辑一致
- sm-t0-closure-r2 N-3.2.8.2 [unattributed]: v5=模型未明确GEMV算术强度2≪脊点76，仅泛提内存带宽限制，未实质覆盖定位 → v6=N7明确指出解码阶段受内存带宽限制，实质刻画了GEMV低算术强度导致memory-bound的机制，与gold主张方向一
- sm-t0-closure-r2 N-5 [rule_narrow]: v5=模型未明确表达可行域的分解逻辑，仅罗列约束条件，缺乏split节点所需的结构化解 → v6=N1明确将硬件可行性约束作为过滤门剔除不可行选项，实质定义了可行域的划分逻辑，与gold节点核心主张一致。
- sm-t0-r5a-r1 N-3.2.2 [unattributed]: v5=模型节点N7/N35仅计算FP16下KV大小，未体现gold要求的2.0x精度分 → v6=N35 明确分解 KV Cache 计算公式并给出 1.68GB 实例，实质刻画每流 KV 字节机制，与 gold 核心
- sm-t0-r5a-r1 N-3.2.9 [unattributed]: v5=模型节点N3提及批次处理潜力但未实质刻画batch增大的双向trade-off机 → v6=N13指出需增大batch摊薄延迟，隐含内存/带宽制约，符合双向trade-off机制
- sm-t0-r5a-r2 N-5.2 [unattributed]: v5=模型未区分W4/W8/W16精度对应的带宽下限，仅计算FP16单一值，未覆盖分精 → v6=N30 实质刻画带宽准入下限机制，基于20token/s反推有效带宽需求，与gold因子角色一致
- sm-t0-r5c-r1 N-2 [unattributed]: v5=模型未明确将有效利用率作为独立分解因子，N3仅提算力利用效率但未刻画其机制/角色 → v6=N3节点明确分析Prefill/Decode阶段计算特征差异并评估90:9:1比例下的实际算力利用效率，实质刻画了有效利
- sm-t0-r5c-r1 N-2.2 [judge_error]: v5=模型未实质刻画调度效率机制，仅N14提及调度开销但未定义其角色 → v6=N14指出高缓存命中使瓶颈转向调度开销，实质刻画调度效率的关键角色，方向一致。
- sm-t0-r5c-r1 N-3.1 [unattributed]: v5=模型节点N3/N15仅分析Prefill计算量特征，未实质刻画prefill时间 → v6=N14 量化 cache 命中使 Prefill FLOPs 降至 10%，实质刻画 prefill 时间占比的分解逻辑
- sm-t0-r5c-r1 N-3.2.3 [unattributed]: v5=模型未实质刻画峰值带宽(bw_peak)作为独立因子的角色/机制，仅提及实际带宽 → v6=N35.1明确讨论实际带宽与峰值带宽(Peak)的关系，实质刻画峰值带宽作为硬件性能上限的角色，与gold因子一致。
- sm-t0-r5c-r1 N-3.2.5 [partial]: v5=模型未刻画权重流顺序大读致近峰值BW的机制，仅提带宽需求 → v6=N38基于权重全量顺序读取计算带宽需求，实质刻画了顺序大读致近峰值BW的机制
- sm-t0-r5c-r1 N-3.2.6.2 [judge_error]: v5=模型节点N38.1/N35.1仅提实际带宽利用率，未明确识别gather操作致η → v6=N35.1 提出实际带宽利用率（Achieved vs Peak），直接对应 η_gather<1 的有效带宽折损机制
- sm-t0-r5c-r1 N-5.2 [unattributed]: v5=模型节点N30/N39带宽阈值（310/270GB/s）与gold W4下限77 → v6=N38 实质刻画带宽准入下限机制，FP16 需求 1.3-1.6TB/s 与 gold W16 1574GB/s 方向一
- sm-t0-r5c-r2 N-1.2.1 [unattributed]: v5=模型节点聚焦GPU功耗（如N39/N40），未明确刻画整机功耗因子及其在成本分解 → v6=N11将整机功耗(P_decode/P_idle)纳入电力成本模型，N39/N40提供兼容数值(0.42-0.56kW≈
- sm-t0-r5e-r1 N-3.2.5 [partial]: v5=JUDGE_ERROR: no JSON in verdict: '我需要判断模 → v6=N38 基于顺序读取全部权重计算带宽需求，隐含顺序大读模式，与 gold 主张一致