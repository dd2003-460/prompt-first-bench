# origin: ai
# idea53-theory 单元 · design（模型 + 操作化 + 控制变量）

## 模型（D 纠正后）
- 表面判断：rate 全相等假设 → 时间∝workload → 瓶颈=主导 workload 类。
- 深层判断：真实 rate ratio → t_i = f_i/rate_i → 瓶颈=argmax t_i。
- 深层信息增益 = 修正量（flip 方向修正 + time shift 粒度细化）。
- 基线闭式（additive tree + iid 扰动 + 对角弹性）：margin 差高斯 → P(flip)=Φ(−M/(ασ√2))。

## 操作化
| 脚本 | 角色 |
|---|---|
| `research/idea53-theory.py` | 主闭式计算（spec 相对速率 + Dirichlet(1,1,1,1) workload 先验，N=20000/硬件，seed=42） |
| `research/idea53-theory-flip.py` | flip/time-shift 主结果脚本（数据 idea53-theory-flip.json） |
| `research/idea53-additive-tree-perturbation.py` | 基线扰动模型（(树,对角)角） |
| `research/idea53-nondiag-toy.py` | 探针#1：弹性非对角（同 branch 共享资源干扰 ρ） |
| `research/idea53-corrnoise-toy.py` | 探针#2：扰动协方差非对角（公共因子特例共模精确抵消） |
| `research/idea53-resistor-model`（树状 2x2） | 深层修正分解成支级+域内两维（flat 归零、四格和=1、段级复现 1D） |
| `research/idea53-supply-bottleneck-info-contribution.py` | 严格信息论因果测量（节点级 MI，commit faa636247） |
| `research/idea53-cross-gradient.py` | make-or-break 交叉梯度（I(L;C)/I(L;F|C) 深份额） |

## 控制变量
- 硬件：5090 / T5000 / 4090 / A100（spec 相对速率；4090/A100 无原生 FP4 → 0.5×fp16 推 [待核验]）。
- 对照臂：占位硬件（rate 全=1）→ 修正量恰 0，证明信息来自 rate-ratio 非 workload 转发。
- MC 对照：N=20000（诊断 N=100000）；闭式 vs MC 相对误差判据 <2%（corrnoise 34/41 通过，
  7 个 FAIL 全在低翻转率尾端=MC 采样噪声 σ≈0.0005）。
- 预注册锚：GOAL.md §0.5 @ eb1b0598c（theory-flip 结果对照用）。
