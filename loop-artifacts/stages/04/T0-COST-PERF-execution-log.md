> 更新：main 4f7c7021a 已提供 canonical `bench/gold/tree.json`，56 节点来源登记见 `tasks/T0-COST-PERF-result/gold-56-provenance.md`；下文为先前阶段历史，尚未获得独立 Reviewer 回执。

# T0 · 04 独立执行记录（暂行）

- 更新 main：`git pull --no-rebase origin main`，main `1359917f7`；修订任务书已将读取路径设为仓库根 loop/，并授权 Lead 代跑交叉验证。旧 BLOCKED 为历史。
- 已读基线报告和代码、根目录 00–04.5 与 SOP；做公开文献检索，四篇 arXiv 摘要页直接验证，其他搜索来源为待复核线索。
- `python3 tasks/T0-COST-PERF-result/model.py` 生成模型结果、敏感性 CSV 和相图 CSV；参数、模型假设、公式与非实际设备的限制在 REPORT 明列。
- `python3 -m unittest discover -s tasks/T0-COST-PERF-result -p 'test_*.py' -v`：8 项通过，检查概率、内存、速率阈值、敏感性变量数、单位和质量线性。测试不证明设备实测性能或数学模型真实。
- 本仓旧 gold 快照 37 唯一 ID（代码块正则提取）且文件首行声明废弃；将原文摘录到 `gold-snapshot-provenance.md`，不把它充当 56 原件。
- 生成十条独立验证请求；尚无两族回执。阶段工作记录非独立 Reviewer 输出，不标 pass；需在真实回执返回后继续、重审。

## 继续执行：main 4f7c7021a
- 沙箱恢复的浅历史与工作树快照不一致；核对快照与远端工作分支逐字节一致，stash 保留后恢复分支历史、合入 main。
- 原 gold JSON 56条、56个不同ID；生成逐项 provenance、硬件规格与9个(S,h)场景、72个独立候选情景以及结果树；用户卡价仅作来源明确的输入，不当成已核市场报价。
- `python3 -m unittest discover -s tasks/T0-COST-PERF-result -p 'test_*.py' -v` 13项通过；未在真实GPU上测试，用户额外交叉验证仍待 Lead。
