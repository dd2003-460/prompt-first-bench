# origin: ai
# scoring-engine 报告 — 结论 + 证据指针

1. **M2 旧口径恒 0（fact_label_coverage 无人写标签）→ v4 改为 limit_first_third_rate×0.5 + has_structure×0.5**，恢复区分度。指针：research/scoring-v4-m2m5fixed.md（置信度：高，口径变更有前后对照表）。
2. **M5 旧口径对 65/90 无行内 URL 产物天然失明 → v4 改加权锚定率（强 1.0/弱 0.5/sources 兜底 0.3）**。指针：同上（置信度：高）。
3. **rubric v3.3 修掉方法论型 gold 的 UNDECIDABLE 盲区**（gold Q2 无数值时不再把查到真实数据的被评对象全判 0）。指针：research/RUBRIC-V3.3-NOTES.md（置信度：高）。
4. **judge 确定性已验证**（temp=0 五次相同）→ 同版本内分数可复现；跨版本比较必须先对齐口径（判分校准规则）。指针：research/RESCORE-V3-NOTES.md（置信度：高）。

## 素材缺口
- v2→v3 之间无独立的臂间排序稳定性检验记录（只有逐版口径 changelog）。
