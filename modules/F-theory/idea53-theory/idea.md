# origin: ai
# idea53-theory 单元 · idea（toy-model 簇：瓶颈判定 × 深层微架构判断）
# 抽取自 research/idea53-theory.py / idea53-theory-flip.md / idea53-resistor-model.md /
# idea53-info-theoretic-contribution.md / idea53-{corrnoise,nondiag,cross}-* 头部

## 命题
浅层枚举（假设各资源 rate 相等 → 时间∝workload）判瓶颈会系统性出错；
深层微架构判断（真实 rate ratio → 时间占比 t_i=f_i/rate_i → argmax）是判断的承重部分。
深层信息增益 = 深层对表面判断的修正量（方向修正 flip + 粒度细化 time shift）。
（来源：research/idea53-theory-flip.md 模型节，D 2026-11-24 纠正后版本）

## 可证伪预言
1. **验证锚（模型对不对的生死线）**：必须复现 D 三例数字
   （T5000 50/50 FP16 占 80% / 70/30 占 63% / 5090 标量 40%+issue 砍半→慢 40%），复现不了=模型不对。
2. **主 claim**：浅层枚举在高比例 workload 上判错瓶颈类型（flip>0），深层修正量纯粹来自
   rate-ratio（占位硬件 rate 全=1 时 flip=shift=0 恰好为零 → 排除 workload 转发平凡性）。
3. **单调性子假设**：修正量随 rate-ratio 极端度单调升。（**已被数据部分否定**：
   A100 0.218 > 5090 0.200 打破严格单调 → 哪个组件主导比 max/min ratio 更重要，措辞须改。）
4. **闭式包络存活**（泛化探针）：弹性非对角（nondiag）与扰动协方差非对角（corrnoise）两轴正交，
   闭式 P(flip|M)=Φ(−M/(ασ√(2(1−ρ)))) 对任意协方差结构精确；对角近似在 ρ→±1 时失效（误差 26%@ρ=-0.9）。
5. **make-or-break 交叉梯度**：fine-conditional 深份额 > coarse 深份额且随深度升 = claim 活；
   实测 I(L;C)=0.0b（rep-scan/t53b/stage-ablation 三源）→ **经验 claim 被判死**。

## 置信度
toy 模型内部 conf 0.85（纯数学闭式+MC 交叉，验证锚全复现）；
但与经验测量的关系是矛盾的（见 report），整体叙事 conf 0.6。
