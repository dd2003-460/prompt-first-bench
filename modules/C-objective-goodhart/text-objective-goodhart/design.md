# origin: ai
# text-objective-goodhart 设计 — 调研矩阵

| 维度 | 取值 |
|---|---|
| 调研通道 | arena agent mode（T-PR-15，loop 01→04.5 全程） |
| 子问题 | 文字目标 Goodhart 机制 / 本地触发实例映射 / 文献真实性核验 |
| 本地触发实例 | v17 层级分解（research/v17-hier-decomposition-blowup.md） |
| 文献核验 | 53 篇：arXiv API 批量 36 + abs 页逐篇 17（429 限流后降级） |
| 覆盖 | T-PR-15 + T51 两份调研引用的全部文献 |

## 操作化
- 纯调研，未改任何代码；交付物=survey 主文 + 回执 + 搜索日志 + 核验记录。
