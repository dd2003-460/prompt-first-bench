# origin: ai
# t23-hetero-judge 设计 — 控制变量矩阵

| 维度 | 取值 |
|---|---|
| 诊断臂 | S0/S1/S2/S3 sources 字段实测（runs/*.json 18 份） |
| judge 通道 | arena agent mode / 本地 GLM-4.7-Flash / Qwen2.5-7B semi-hetero（port 1234, temp=0） |
| 工件 | 18 份（A-E 组），Gold Q1-Q5 |
| 局限 | 同族不同代际（Qwen2.5 vs Qwen3.8），非真异源，conf cap 0.5 |

## 操作化
- 阻塞登记表（通道/状态/根因）+ 恢复方案；semi-hetero 分析按臂出 per-arm 表并与同族分并列。
