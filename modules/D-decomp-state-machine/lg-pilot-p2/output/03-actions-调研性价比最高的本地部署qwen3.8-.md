# 03 Actions: 调研性价比最高的本地部署qwen3.8-27b的硬件系统

## [1] 确定qwen3.8-27b模型技术需求（显存/内存/CPU/存储）
- depends: 
- output: 技术需求清单
- accept: 对照§1 test验证参数完整性
- owner: agent

## [2] 筛选满足需求的GPU型号（单卡/多卡方案）
- depends: 1
- output: GPU候选列表
- accept: 显存容量≥模型需求且支持FP16/BF16
- owner: agent

## [3] 评估CPU/内存/存储配置组合
- depends: 1, 2
- output: 硬件配置矩阵
- accept: 内存≥2×模型大小且IOPS达标
- owner: agent

## [4] 计算各配置方案TCO（硬件+电力+维护）
- depends: 3
- output: 成本对比表
- accept: 包含3年运维成本且数据源可追溯
- owner: agent

## [5] 生成性价比评分（性能/成本比）
- depends: 4
- output: 评分排名表
- accept: 采用§1 test基准测试数据归一化
- owner: agent

## [6] 输出Top3推荐方案及风险说明
- depends: 5
- output: 调研报告
- accept: 用户确认方案可行性并签字
- owner: agent

## [7] 用户决策选定最终方案
- depends: 6
- output: 采购订单
- accept: 用户书面批准配置清单
- owner: user
