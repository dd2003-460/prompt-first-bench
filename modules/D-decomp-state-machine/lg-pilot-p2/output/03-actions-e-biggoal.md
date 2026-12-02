# 03 Actions: 调研性价比最高的本地部署qwen3.8-27b的硬件系统(预算维度: 整机价格/功耗/噪音, 并发>=6, 24h稳定)

## [1] 确定硬件规格基线
- depends: 
- output: 硬件规格文档（GPU型号/数量/内存/存储/电源）
- accept: 文档包含4xV100 SXM2 16GB+≥128GB RAM+NVMe SSD+冗余电源，符合§2功耗≤180W约束
- owner: user

## [2] 市场调研主流服务器方案
- depends: 1
- output: 3家以上供应商报价单（含整机价格/功耗/噪音参数）
- accept: 报价单覆盖Dell/HPE/Supermicro等品牌，明确标注TDP与噪音值（dB）
- owner: agent

## [3] 筛选候选硬件组合
- depends: 2
- output: 候选清单（≤3套方案）
- accept: 每套方案满足并发≥6（基于§4吞吐衰减曲线反推最小GPU数），且24h稳定性设计（ECC内存/RAID）
- owner: user

## [4] 采购测试硬件
- depends: 3
- output: 到货硬件+安装日志
- accept: 硬件与候选清单一致，完成BIOS/驱动/vLLM环境部署（§3端口8787可用）
- owner: agent

## [5] 执行并发压力测试
- depends: 4
- output: 测试报告（并发6/8/10下的tok/s/延迟/错误率）
- accept: 并发6时吞吐≥175 tok/s（§4基准），连续运行2h无OOM/崩溃
- owner: agent

## [6] 24小时稳定性验证
- depends: 5
- output: 监控日志（CPU/GPU温度/内存泄漏/服务中断次数）
- accept: 24h内服务可用性≥99.9%，GPU温度≤85℃，无未捕获异常
- owner: user

## [7] 实测噪音与功耗
- depends: 6
- output: 噪音/功耗数据表（满载/空闲状态）
- accept: 满载噪音≤55dB@1m（参考ANSI S12.22），整机功耗≤180W（§2约束）
- owner: agent

## [8] 计算总拥有成本（TCO）
- depends: 2, 7
- output: TCO对比表（3年周期：采购+电费+维护）
- accept: 电费按0.8元/kWh计算，维护费含硬件保修与潜在更换成本
- owner: user

## [9] 生成最终选型报告
- depends: 5, 6, 7, 8
- output: 推荐方案+决策依据文档
- accept: 明确最优方案在价格/功耗/噪音/稳定性四维度的权衡结论，附原始数据链接
- owner: agent
