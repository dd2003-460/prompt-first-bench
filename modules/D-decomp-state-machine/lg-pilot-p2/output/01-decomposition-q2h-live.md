# 01 Decomposition: 【结构提示：本题根标量=每千次合格回答的总成本。请对该标量做因子分解（找出决定它数值的因子），不要罗列"建设该系统需要哪些工程模块"。题面中的固定预算(双卡24GB/API额度)是约束不是待分解因素。】我要为一个内部代码助手选一个开源大模型，主要任务是函数级代码补全（Python/JS）和通用指令跟随，预算是单台双卡24GB或等效API额度。候选有Qwen3-32B、Qwen2.5-Coder-32B-Instruct、Mistral-Small-2501-24B、GLM-4-32B-0414、DeepSeek-Coder-V2-33B、Llama-3.3-70B-Instruct(W4)。请拆解决定「每千次合格回答的总成本」的所有因素，并判断哪个模型最划算。

## [F1] 推理效率
- status: atomic
- sub: 吞吐量(tokens/s), 首token延迟(ms), 批处理容量
- note: empty
- sub_detail:
  - 吞吐量(tokens/s): 交付物=基准测试报告(含硬件配置) | 验收=在双卡24GB环境下≥50 tokens/s
  - 首token延迟(ms): 交付物=延迟测试日志 | 验收=平均首token延迟≤200ms
  - 批处理容量: 交付物=压力测试记录 | 验收=最大稳定批处理大小≥32

## [F2] 模型准确率
- status: atomic
- sub: 代码补全BLEU分数, 指令跟随准确率, 幻觉率
- note: empty
- sub_detail:
  - 代码补全BLEU分数: 交付物=HumanEval/MBPP测试集结果 | 验收=代码补全BLEU≥0.45
  - 指令跟随准确率: 交付物=IFEval测试集结果 | 验收=指令遵循准确率≥85%
  - 幻觉率: 交付物=事实性问答测试集结果 | 验收=幻觉率≤5%

## [F3] 硬件资源需求
- status: atomic
- sub: 显存占用(GB), CPU核心数, 内存需求(GB)
- note: empty
- sub_detail:
  - 显存占用(GB): 交付物=显存监控截图 | 验收=双卡总显存占用≤45GB
  - CPU核心数: 交付物=系统资源监控报告 | 验收=峰值CPU使用≤16核
  - 内存需求(GB): 交付物=内存占用日志 | 验收=峰值内存≤64GB

## [F4] API调用成本
- status: atomic
- sub: 输入token单价($/1K), 输出token单价($/1K), 免费额度
- note: empty
- sub_detail:
  - 输入token单价($/1K): 交付物=API定价页面截图 | 验收=≤$0.0005/1K tokens
  - 输出token单价($/1K): 交付物=API定价页面截图 | 验收=≤$0.0015/1K tokens
  - 免费额度: 交付物=账户余额查询记录 | 验收=每月免费额度≥1M tokens

## [F5] 维护与支持
- status: atomic
- sub: 模型更新频率, 社区活跃度, 文档完整性
- note: empty
- sub_detail:
  - 模型更新频率: 交付物=GitHub提交历史 | 验收=近3个月≥2次重大更新
  - 社区活跃度: 交付物=GitHub Issues响应速度 | 验收=平均Issue响应时间≤48h
  - 文档完整性: 交付物=官方文档覆盖率检查 | 验收=覆盖90%+核心功能

## [gap:g1] 缺少各模型在双卡24GB环境下的实测吞吐量数据 (kind=local)

## [gap:g2] 未提供各模型在代码补全任务上的精确BLEU分数对比 (kind=local)

## [gap:g3] API定价信息可能随时间变化，需实时 (kind=local)
