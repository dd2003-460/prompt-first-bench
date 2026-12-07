# origin: ai
# idea53-theory 单元 · report（结论带文件指针 + 置信度）

## 结论
1. **toy 模型验证锚全复现**（T5000 50/50→FP16 80% / 70/30→63% / 5090 标量 40%+慢 40%），
   模型成立。→ `research/idea53-theory-flip.md`（conf 0.9，纯数学一手）
2. **主 claim 成立（toy 内）**：浅层枚举在 43-56% workload 上判错瓶颈类型
   （4090 flip=0.563 / 5090 0.527 / A100 0.556 / T5000 0.434）；
   占位硬件对照 flip=shift=0 恰好为零 → 深层信息=微架构 rate-ratio，非 workload 转发。
   → 同文件（conf 0.85）
3. **单调性子假设被部分否定**：T5000（最温和）修正最小、4090（最极端）最大，
   但 A100(0.218)>5090(0.200) 打破严格单调 → 措辞改"修正量与 rate-ratio 结构相关，非仅极端度"。
   → 同文件（conf 0.85）
4. **闭式包络在两轴泛化中存活**：nondiag（弹性非对角）与 corrnoise（协方差非对角）
   闭式 vs MC <2%（34/41，7 FAIL 全在 MC 噪声尾端）；对角近似在 ρ=±0.9 时误差 26%。
   → `research/idea53-nondiag-toy-results.md`、`research/idea53-corrnoise-toy-results.md`（conf 0.85）
5. **电阻模型 2x2 分解成立**：深层修正=支级+域内两维，flat 归零、四格和=1、段级复现 1D。
   → `research/idea53-resistor-model.md`（conf 0.85）
6. **⚠️ 经验 claim 被判死（与 toy 结论矛盾，本单元的核心张力）**：
   严格节点级 MI（faa636247）显示 I(X;Y)≈0.0042 bits、L2 主导 63%、深层点增益为负
   → "#53 claim（深层贡献更大）不被支持"，修正版撤回初版"支持"判断；
   交叉梯度 make-or-break 三源 I(L;C)=0.0b → claim 判死。
   → `research/idea53-info-theoretic-contribution.md`、`research/idea53-cross-gradient.md`（conf 0.85）
   **调和读法（未定论）**：toy 证"给定 rate-ratio 信息，深层判断在数学上承重"；
   经验测量证"LLM 树的深层节点实际没携带该信息"——模型对 vs 系统没用，两结论不互斥但论文叙事须分清。

## 素材缺口
- `idea53-cross-domain-replication` 与 `idea53-theory-mi/-reorder` 的结果结论未读（只登记了文件），
  跨域复制是否通过标 [待核验]。
- 4090/A100 无原生 FP4 的 rate 用 0.5×fp16 推，[待核验]（flip.md 局限节明示）。
- 真实 LLM 推理 workload 偏置未建模（先验=Dirichlet 均匀），flip/shift 是每节点得分非严格 MI
  （theory-mi.py 是补救，结果未读）。
