# origin: ai
# text-objective-goodhart 报告 — 结论 + 证据指针

1. **T-PR-15 调研完成**（arena，2026-11-11，loop 01→04.5 全程，纯调研未改代码）；交付物=survey 主文+回执+搜索日志。指针：research/text-objective-goodhart-survey.md + research/T-PR-15-RECEIPT.md（置信度：高，回执含 commit_sha 可溯源）。
2. **文献真实性硬门禁执行到位：53 篇引用文献全部核验**（API 36 + abs 页 17，429 限流降级留痕）。指针：research/literature-verification-53.md（置信度：高，核验方式为硬证据）。
3. **本地触发实例 v17 爆炸被机制清单解释**（v17=无限预算+弱去重的过度分解，99% 节点近义重复）。指针：research/v17-hier-decomposition-blowup.md（置信度：高，根因有节点级数据）。

## 素材缺口
- survey 的机制清单未与 B 侧 objfmt-hack 实验结果做正式对账（两边结论方向需 Lead 核）。
