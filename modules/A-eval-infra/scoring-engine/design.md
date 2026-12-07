# origin: ai
# scoring-engine 设计 — 控制变量矩阵

| 维度 | 取值 |
|---|---|
| 版本臂 | scoring v1(91 runs) / RESCORE-V3(61 runs) / v3.3(M1 修正) / v4-m2m5fixed / v4-m7(90 runs) |
| 数据批 | runs-r293 61 runs；90-run 全量；v1 91 runs |
| judge | qwen3.8-27b @8787, temp=0, 确定性已验（5× 相同） |
| 模型 | 被评对象固定 27b，臂 = prompt 复杂度 S0..S5 |

## 操作化
- 纯规则维度（M2/M3/M5/M6）+ LLM judge 维度（M1/M4）；smart truncation 两遍；type-aware gold 抽取。
- 每版修正留 NOTES 文件（改了什么/为什么），可回溯。
