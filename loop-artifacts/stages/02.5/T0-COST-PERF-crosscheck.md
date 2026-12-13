> 更新：main 4f7c7021a 已提供 canonical `bench/gold/tree.json`，56 节点来源登记见 `tasks/T0-COST-PERF-result/gold-56-provenance.md`；下文为先前阶段历史，尚未获得独立 Reviewer 回执。

# T0 · 02.5 交叉核验记录（未完成）

Lead 授权攒批代跑，详见 `tasks/T0-COST-PERF-result/xcheck-requests.md`。本地对照发现：PagedAttention 的 KV 内存共享不等同 HBM 读带宽共享；FlashAttention 降 IO 不消去精确注意力算术；原始 baseline 的 90% token 前缀不是 90% 请求缓存命中率。上述是源与模型的对照，不等于两个独立 LLM 交叉验证，未声称 pass。

公开论文来源和设备/场景之间存在明显迁移边界，仍需 64K 模型和指定精度的实测；原件缺失导致无法校验 56 节点。对最大结论的主动攻击：相同 G、理想共享和设备峰值不能推出普适最优；队列结构、算子调度、TP、质量和成本都可逆转排序。详情见请求单与报告。

## 本轮请求 X11–X12
已将 Lead脚本 batch/α/比值/层数核对与 V100实际适配单独补入 `tasks/T0-COST-PERF-result/xcheck-requests.md`；没有收到真实 JSON，仍待 Lead 实际执行，不伪造成功。
