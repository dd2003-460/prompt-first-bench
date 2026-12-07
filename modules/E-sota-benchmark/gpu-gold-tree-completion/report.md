# origin: ai
# gpu-gold-tree-completion — 结论 + 证据指针

1. **MFU 4 因子乘法分解不成立**（D 提议的 SM 占用率×TensorCore 利用率×L2 命中率×kernel 效率）：因子量纲/分母不齐，L2 命中率不直接折损 FLOPs。采纳替代：MFU = 时间占比 × kernel 级 FLOPs 效率（恒等 2 因子）+ 按 kernel 类型分层统计（dense GEMM/attention/norm/通信/launch gap）。指针：research/mfu-microarch-decomposition.md（置信度：高，Perplexity + arXiv:2609.12923 双源交叉，该论文明确批评 sm__throughput 当 occupancy 的误用）。
2. **"统一区间"不存在 → 改条件化参考值**：TensorCore 利用率/prefill MFU 查不到统一区间（不同模型/batch/精度差异过大），硬凑会污染 gold 树。规划修正落盘（2026-11-19）。指针：同上行（置信度：高，Perplexity 查不到 + 2609.12923 按 6 种 kernel role 分别给值的印证）。
3. **TCO 现有分解基本闭合**：持有成本 42.8%+49.3%+8.0%=100.1%；缺运维/网络/软件/人力/机会成本项，份额重分配待 arena 调研行业标准。指针：design.md B1-B3（置信度：中，审计已做、补项未完成）。
4. **12-06 S5 目标函数闭环线**：敏感性 winner = 3090×4 NVFP4（$0.256/task），prior-vs-real 10/39 变量偏差 17-49%；公式核验（T-S5-FORMULA-XCHECK）派发 arena 在跑。指针：../../../tasks/decomposition-gold-completion.md（置信度：中，分解落盘、复算 c_pass 矩阵未回）。

## 素材缺口
- TCO 行业份额标准（运维/网络/软件）未调研到位（design.md 缺口表 B2）。
- TPU/片上内存公式适用性未验证（P3 悬置）。
- L0-L5/calc.py 历史文件下落未核（design.md 留空项）。
