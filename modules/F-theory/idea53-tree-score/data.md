# origin: ai
# idea53-tree-score 单元 · data（补写 2026-12-08）

## 原位产物（本单元 data/ 下，不搬迁）
| 文件 | 角色 |
|---|---|
| `idea53-judge-noisefloor-prereg-20261201.md` + `-result-20261201.md` | LLM judge 纯噪声底探针：预注册 + 独立结果（先写后跑） |
| `idea53-dominant-mechanism-stability-prereg-20261202.md` + `-scan-report-20261202.md` | 主导机制稳定性第二判据族：预注册（commit b7010d56b）+ 扫描报告（seed=42, N=2000/点） |
| `idea53-tree-score-crossdomain-prereg-20261202.md` + `-proposal-20261202.md` | 树级 Q_A 跨域稳定性验证：预注册 + 方案提案 |
| `idea53-tree-score-gpu-deepdive-prereg-20261202.md` | GPU 域 Q_A 域内深度/极限探测：预注册 |
| `idea53-tree-score-validity-batch2-prereg-20261202.md` + `-closure-report-20261202.md` | 树级 score 效度补强子步 4：预注册 + 结案报告 |

## 共性
- 全部走"预注册先写后跑"纪律（prereg 文件带 commit 锚点，先于 result 落盘）。
- MC 参数：seed=42，N=2000/点（dominant-mechanism 扫描）。

## 关联（module 级原位）
- 上游 toy 模型脚本：`../research/idea53-theory*.py`（idea53-theory 单元）
- 消费方：树级打分喂给 #53 瓶颈判定（见 idea53-theory/report.md）

## 素材缺口
- 各 result/closure 报告的**数值结论**未逐一摘录（只核了标题+预注册头），具体 Q_A 数值以各文件为准，此处不转录。
