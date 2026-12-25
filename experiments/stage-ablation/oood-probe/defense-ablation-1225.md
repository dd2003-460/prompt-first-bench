# 12-25 防御层消融：新gate+全防御(A) vs 纯prompt gate(B)

D 问："防御就是更多机械验证器吧，但我已经不确定他的效果了，如果只有 prompt gate 呢？你跑过这两个的对比吗？"
→ 没跑过（Q2/Q4/necessary/去重/gap_check/扇出/贡献剪枝全是硬编码无开关）。本轮加 `use_mechanical_filters` 总开关（默认 True 行为不变），跑单变量对比。

## 口径（两臂唯一差异 = 防御开关，其余字节级一致）
- 27b @ 8787，max_depth=2，webllm 关，其余检索通道开，slim prompt + g-enum
- A = `probe_g_layer.py`（use_mechanical_filters=True，全防御）
- B = `probe_g_layer_nomach.py`（use_mechanical_filters=False，纯 prompt gate）
- n=1/arm（单 run，temp 0.3）。**方差未知，方向性结论，非显著性结论。**

## 结果

| 维度 | A 新gate+全防御 | B 纯prompt gate |
|---|---|---|
| 节点数 | **8** (L1×5+L2×3) | **20** (L1×4+L2×16) |
| 耗时 | 430s | 598s |
| gate 判定 | 8 次，**8 FAIL** | 15 次，**15 FAIL** |
| 独立想出的例外 | 44 条 | 73 条 |
| 同父高重叠对(>0.35) | **0** | **1**（Prefill/Decode 吞吐，边界合理） |
| status | verified 5 / degraded 3 | verified 14 / degraded 6 |
| 接受现状(rework耗尽) | 1 次 | 5 次 |
| 回退次数 | 5 | 8 |
| 防御过滤器触发 | fanout cap(8/12丢2)+gap_check 有 | **0（确实全关）** |

## 归因（一手日志核过）
1. **8 vs 20 的主因是机械过滤器，不是 gate。** 两臂 gate 几乎 100% FAIL（A 8/8、B 15/15），行为一致。差异在上游：A 的扇出/necessary/Q2/Q4/去重在进 gate 前就把候选砍掉了（日志实证 fanout cap 丢 2、gap_check 触发），B 没有 → 候选多 2.5× → 进 gate 流量大 → rework 多 → "接受现状"放行多（B 5 次 vs A 1 次）→ 树更大。
2. **质量没塌。** B 多出的 12 个 L2 里同父重复只有 1 对，且那对（Prefill vs Decode 吞吐）是合法区分不是同义变体。verified 率 B 70% > A 62%。→ 这轮里机械过滤器拦的不是明显垃圾，主要是把树砍小了。
3. **gate 100% FAIL 的机制（12-25 晚修正，S85）：不是"常数不做选择"，是正交判据偏严 + rework 不收敛。** 逐条读 A 臂 8 个 verdict 的 issue 文本后修正：每个 FAIL 都引了具体且大多成立的理由（正交 FAIL 7/8：成本模型 vs 性能-成本权衡确是同一指标两侧；完备 FAIL 6/8：缺内存带宽/多卡互联/PUE/序列长度/敏感性分析，都是真缺口）。gate 在 issue 层面有区分度，但正交判据把流水线依赖/共同构成总量的分量也算违规 → verdict 层面全 FAIL → 全靠 rework 耗尽兜底。修正动作：单变量改正交判据（relaxed-orth probe 验证中）。

## 诚实边界
- n=1/arm，单题（27B 硬件性价比），单 run。方向可信，幅度不可信。要定"防御值不值"得 n≥3 + 多题。
- "质量没塌"是这一题的观察，不是普适结论——同义变体膨胀是历史事故（Goodhart），这轮没复现 ≠ 不会复现。
- gate 100% FAIL 是新 gate 文案（独立想例外）偏严的信号，还是 27B 分解本身就达不到 gate 标准，未分离。

## 裁决（12-25 晚更新）
- **架构决策（D 12-25 提出，S84）**：机械验证归评测场景——有 gold 时机械 judge 是测 AI 能力的尺子（公式验证必要）；无 gold 真实任务 loop 内零机械层（纯 LLM 查询→分解→gate→rework）。机械防御层在无 gold 时是无根启发式（阈值根都在 gold），不贡献真值只增噪声。本消融 B 臂（纯 prompt gate）质量没塌 + verified 率更高，支持此判断。
- 防御层在无 gold 场景不是"防垃圾"（这轮没拦到垃圾），是"控树大小"。若目标是丰富分解，纯 prompt gate 够用且更便宜（少一堆 LLM 判官调用）。
- gate 100% FAIL 的真机制是正交判据偏严（S85 修正，非"常数"）：relaxed-orth probe（单变量改正交判据，完备性不动）验证中，目标 FAIL 率落到有区分度区间。
- 下一步：relaxed-orth 结果 + n≥3 复跑 + 1 道新题，看同义变体膨胀是否在更大样本下复现。
