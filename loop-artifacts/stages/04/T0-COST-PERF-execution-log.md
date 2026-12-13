# T0 · 04 独立执行记录（暂行）

- 更新 main：`git pull --no-rebase origin main`，main `1359917f7`；修订任务书已将读取路径设为仓库根 loop/，并授权 Lead 代跑交叉验证。旧 BLOCKED 为历史。
- 已读基线报告和代码、根目录 00–04.5 与 SOP；做公开文献检索，四篇 arXiv 摘要页直接验证，其他搜索来源为待复核线索。
- `python3 tasks/T0-COST-PERF-result/model.py` 生成模型结果、敏感性 CSV 和相图 CSV；参数、模型假设、公式与非实际设备的限制在 REPORT 明列。
- `python3 -m unittest discover -s tasks/T0-COST-PERF-result -p 'test_*.py' -v`：8 项通过，检查概率、内存、速率阈值、敏感性变量数、单位和质量线性。测试不证明设备实测性能或数学模型真实。
- 本仓旧 gold 快照 37 唯一 ID（代码块正则提取）且文件首行声明废弃；将原文摘录到 `gold-snapshot-provenance.md`，不把它充当 56 原件。
- 生成十条独立验证请求；尚无两族回执。阶段工作记录非独立 Reviewer 输出，不标 pass；需在真实回执返回后继续、重审。
