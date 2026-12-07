# origin: ai
# salpha-objective 报告 — 结论 + 证据指针

1. **S_α 区分度主要来自 structural 项，redundancy 罚项几乎不起作用（5.5%）；真正防 v17 式爆炸的是 fanout cap=8 不是 β 罚项**（r12 303 节点树：S_α 91.44→256.14，structural 97.18→267.78）。指针：research/s-alpha-r12-audit.md（置信度：高，数值可直接复算）。
2. **v17 爆炸根因在设计不在数据**：1930 节点/10 轮收敛但有效正交维度仅 ~6-8 个，99% 近义重复被弱去重放大；20GB 产物=过度分解×全量 evidence 落盘×多题多 rep。指针：research/v17-hier-decomposition-blowup.md（置信度：高）。
3. **T51 novelty 判定：结论先行式 prior-art 完成**（S(T)=Σₙ n·ln(kₙ) 构造的撞车扫描）。指针：research/objective-function-priorart-SNOWBALL-T51.md（置信度：中，arena 单通道）。
4. **E 块（自写目标函数进回路+方差感知）停在设计 v1，未实现**（实现前需 smoke test 验证 EA1/EA2）。指针：research/e-objective-variance-design.md（置信度：高，状态明确）。

## 素材缺口
- icl-hack β=0 臂 2026-11-19 启动时的 run 结果未在 module 内落盘（beta0-vs-beta3.md 只写到"在跑"）。
