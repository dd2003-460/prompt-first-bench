# 03 Actions: 调研性价比最高的本地部署qwen3.8-27b的硬件系统(预算维度: 整机价格/功耗/噪音, 并发>=6, 24h稳定)

## [A1] 明确需求参数（并发≥6、24h稳定、预算上限、噪音阈值）
- depends: 
- output: 需求规格书
- accept: 用户签字确认
- owner: user

## [A2] 收集候选硬件方案（含4xV100 SXM2 16GB等）
- depends: A1
- output: 候选方案清单（≥5种）
- accept: 覆盖主流GPU/服务器型号
- owner: agent

## [A3] 评估各方案整机价格/功耗/噪音
- depends: A2
- output: 硬件评估表
- accept: 含实测/标称数据及来源标注
- owner: agent

## [A4] 验证vLLM兼容性与max_model_len=262144支持
- depends: A3
- output: 兼容性报告
- accept: 通过vLLM官方文档+本地测试日志
- owner: agent

## [A5] 搭建测试环境（选定Top3方案）
- depends: A4
- output: 测试环境就绪
- accept: 硬件安装完成且驱动正常
- owner: agent

## [A6] 执行24h压力测试（并发=6/8/10）
- depends: A5
- output: 测试报告（吞吐/错误率/温度）
- accept: 连续24h无崩溃且吞吐≥175tok/s@6并发
- owner: agent

## [A7] 计算TCO（电费/维护/折旧）
- depends: A6
- output: TCO对比表
- accept: 含3年周期成本明细
- owner: agent

## [A8] 综合性价比排序并推荐
- depends: A7
- output: 最终推荐方案
- accept: 用户确认接受推荐
- owner: user
