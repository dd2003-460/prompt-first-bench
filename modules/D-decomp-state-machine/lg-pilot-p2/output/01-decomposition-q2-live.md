# 01 Decomposition: 我要为一个内部代码助手选一个开源大模型，主要任务是函数级代码补全（Python/JS）和通用指令跟随，预算是单台双卡24GB或等效API额度。候选有Qwen3-32B、Qwen2.5-Coder-32B-Instruct、Mistral-Small-2501-24B、GLM-4-32B-0414、DeepSeek-Coder-V2-33B、Llama-3.3-70B-Instruct(W4)。请拆解决定「每千次合格回答的总成本」的所有因素，并判断哪个模型最划算。

## [H1] 硬件资源需求
- status: atomic
- sub: GPU显存占用(FP16/INT8), 计算吞吐量(tokens/s), 内存带宽需求, 多卡通信开销, 服务器折旧/租赁成本
- note: empty
- sub_detail:
  - GPU显存占用(FP16/INT8): 交付物=显存占用测试报告(含不同精度对比) | 验收=FP16下≤48GB(双卡24GB), INT8下≤32GB
  - 计算吞吐量(tokens/s): 交付物=吞吐量基准测试脚本+结果CSV | 验收=单卡≥50 tokens/s (batch=1)
  - 内存带宽需求: 交付物=内存带宽压力测试日志 | 验收=持续负载下带宽利用率<80%
  - 多卡通信开销: 交付物=NCCL通信效率测试报告 | 验收=双卡通信延迟<5ms
  - 服务器折旧/租赁成本: 交付物=TCO计算模型(Excel) | 验收=3年TCO≤$15k(自建)或≤$0.001/千次(API)

## [I1] 推理性能
- status: atomic
- sub: 首token延迟(ms), 生成速度(tokens/s), 并发请求处理能力, 批处理效率(batch size优化), 长上下文处理稳定性
- note: empty
- sub_detail:
  - 首token延迟(ms): 交付物=延迟分布直方图(P50/P95) | 验收=P95≤500ms (batch=1)
  - 生成速度(tokens/s): 交付物=速度-长度曲线图 | 验收=平均≥30 tokens/s (512 token输出)
  - 并发请求处理能力: 交付物=压测报告(k6/JMeter) | 验收=支持≥20 QPS (P99<2s)
  - 批处理效率(batch size优化): 交付物=批处理效率对比表 | 验收=最优batch size下吞吐量提升≥30%
  - 长上下文处理稳定性: 交付物=长文本测试用例集(8k/32k) | 验收=32k上下文下无OOM且准确率衰减<5%

## [Q1] 模型质量
- status: atomic
- sub: 代码补全准确率(HumanEval/MBPP), 指令跟随一致性(MMLU/IFEval), 幻觉率(事实性错误), 领域适配性(Python/JS专项), 安全过滤有效性
- note: empty
- sub_detail:
  - 代码补全准确率(HumanEval/MBPP): 交付物=评测数据集+得分报告 | 验收=HumanEval≥75%, MBPP≥80%
  - 指令跟随一致性(MMLU/IFEval): 交付物=指令遵循测试集+得分 | 验收=MMLU≥70%, IFEval≥85%
  - 幻觉率(事实性错误): 交付物=事实性问答测试集(100题) | 验收=错误率≤5%
  - 领域适配性(Python/JS专项): 交付物=领域专项测试集(500例) | 验收=Python/JS补全准确率≥85%
  - 安全过滤有效性: 交付物=安全攻击测试集(50例) | 验收=敏感内容拦截率≥95%

## [D1] 部署与维护
- status: atomic
- sub: 环境配置复杂度(Docker/K8s), 依赖冲突风险(CUDA/驱动), 监控告警体系(Prometheus/Grafana), 模型热更新机制, 故障恢复时间(RTO)
- note: empty
- sub_detail:
  - 环境配置复杂度(Docker/K8s): 交付物=部署手册+CI/CD流水线配置 | 验收=新环境部署时间≤2小时
  - 依赖冲突风险(CUDA/驱动): 交付物=依赖兼容性矩阵 | 验收=CUDA 12.1+PyTorch 2.1稳定运行
  - 监控告警体系(Prometheus/Grafana): 交付物=监控面板截图+告警规则配置 | 验收=关键指标(延迟/错误率)实时可见
  - 模型热更新机制: 交付物=热更新流程文档+测试记录 | 验收=更新过程服务中断<30秒
  - 故障恢复时间(RTO): 交付物=故障演练报告 | 验收=RTO≤5分钟

## [C1] 合规与扩展性
- status: atomic
- sub: 许可证类型(Apache/MIT/自定义), 数据隐私合规(GDPR/CCPA), API限流策略(QPS/TPM), 多租户隔离能力, 未来升级路径(量化/蒸馏)
- note: empty
- sub_detail:
  - 许可证类型(Apache/MIT/自定义): 交付物=许可证合规审查报告 | 验收=允许商用且无额外费用
  - 数据隐私合规(GDPR/CCPA): 交付物=数据处理流程图+合规声明 | 验收=满足GDPR第32条技术要求
  - API限流策略(QPS/TPM): 交付物=限流配置文档+测试报告 | 验收=支持动态调整QPS/TPM
  - 多租户隔离能力: 交付物=租户隔离架构设计文档 | 验收=资源隔离率100%
  - 未来升级路径(量化/蒸馏): 交付物=技术路线图文档 | 验收=支持INT4/INT8量化且性能损失<10%

## [gap:g1] 缺少各模型在目标硬件(双卡24GB)上的实测显存/速度数据 (kind=local)

## [gap:g2] 未包含API供应商的阶梯定价与免费额度政策 (kind=local)

## [gap:g3] 缺乏针对内部代码库的领域微调成本评估 (kind=local)

## [gap:g4] 未考虑模型更新频率对维护工时的影响 (kind=local)

## [gap:g5] 缺少安全漏洞扫描与渗透测试结果 (kind=local)

## [gap:g6] 未量化不同团队规模下的并发需求差异 (kind=local)
