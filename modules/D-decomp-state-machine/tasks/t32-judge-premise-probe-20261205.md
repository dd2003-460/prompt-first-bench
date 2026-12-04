# T32 承重前提探针：judge = 化简+代入，成立吗？（2026-12-05, Lead 直跑, sympy 1.14.0）

## 结论
**主链成立，约束节点成立，场景分支有坑（Piecewise 朴素代入返回 nan）。**

## 证据（一手, 本轮工具输出）
1. **主链恒等式**：sympy 符号化树内主链（c_pass = c_hour/(u·λ_raw·G)，c_hour = 摊销+电费+故障，λ_raw = 3600/(t_pre+t_dec/n)），
   `simplify` 两种写法差 = 0；代入赢家配置（η_bw=0.80, MFU=0.45, tp_eff=0.81）复现 calc.py ground truth：
   **c_pass = 0.6807¢（锚点 0.679, 差 0.25%）, prefill:decode = 40.1:59.9（锚点 40:60）**。
   （ground truth 由直接 import calc.py 跑 c_pass('3090',4,'W4',2) 得到，非手抄。）
2. **约束节点（N-5.1 类）**：`solve(n*kv + w <= mem_avail, n)` 正常出 n_cap 界 → 不等式判 pass/fail 可机械化。
3. **场景分支（坑）**：`Piecewise((14, scene==0),(27, scene==1),(54, scene==2)).subs(scene,0)` 返回 **nan**——
   朴素「先代入后化简」在条件分支上失效。T32 规格必须规定：场景选择（scene 赋值）发生在代入之前，
   或分支节点用显式 `W(W4)` 查表函数而非 Piecewise。

## 对 T32 的含义
- 「judge 只需化简+代入」对 split/leaf 恒等式节点成立（占绝大多数），sympy 足够，不需自研解析器。
- 变量表必须带**类型列**（常数/查表键/场景键），judge 按类型路由：常数→直接代入，查表键→dict 查，场景键→先选支后代入。
- 弹性/排名类检查（calc.py 的数值微分）不属于 judge 职责，留在 calc.py 侧。

## 备注
探针第一版有两个自己的 bug（power_kw 用了 1.4 应为 1.7；ratio 分母漏了 /n），已用 calc.py 直接 import 的 ground truth 校正——
这本身印证了「锚点必须来自独立一手执行，不能来自探针自身的代入链」。
