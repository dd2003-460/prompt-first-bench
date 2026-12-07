# origin: ai
# optimize-T35 — 设计（据 goal.md/S8E-pilot-results.md 反推补段）

| 维度 | 取值 |
|---|---|
| 臂 | S7（无验证）/ S7F（+format 规则）/ S7V（两 pass 生成→验证→修正）/ S8E（S7F + 内嵌 claim-verification，单 pass） |
| 题 | Q1 + Q4 |
| reps | 2/臂/题（pilot） |
| 模型 | qwen3.8-27b vLLM temp=1（pilot scorer） |
| 指标 | M1（断言命中）/ M4（缺口）/ M6（引用）/ wall_s |
| 附加任务 | 数字一致性复核：产出"文件+行号+旧值+正确值"修正清单（不直接改已有文件） |

## 操作化
- 脚本 s8e_pilot.py（独立于 ablation_harness）；写隔离=只新建 optimize-T35/ 下文件。
