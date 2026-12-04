# origin: ai
# T28 L4 伪影修复回执（2026-12-04）

## 修了什么（只动 mech_formula_judge.py 的 L4 部分, L1/L2/L3 零触碰）

1. **单位族归一（bytes→GB / MB/s→GB/s）**
   - `L4_UNIT_SCALE['MB/s']` 1/1024 → 1/1000（树内吞吐用十进制 SI, 614400 MB/s = 614.4 GB/s）。
   - 新增 `_l4_infer_unit`: 一侧无单位且裸比超 5% 时, 在有单位侧同族内逐一尝试单位, **恰好一个单位**（按标度去重）能在 5% 内吻合才采信; 零/多命中 → 保持 fail。防把真 1000x 算术错当单位换算吞掉。
   - 变量检查点 actual 求值改为**先剥单位再 clean**（原序 clean 后 `... 2 bytes` 残留致解析失败 → actual=None → 漏检, N8 实证）。

2. **floor（整数物理量取整）**
   - `L4_FLOOR_LHS_RE`（N_max/N_streams/N_min 等）或 claim 含 `\lfloor`/`floor(` 时, RHS 求值后 `math.floor` 再比。两条路径（变量检查点 + 声明链）都套用。
   - **不做全局取整**——仅这两类触发, 防吞掉非整数的真算术错。

3. **等式抽取边界**
   - **恒等式**: RHS 变量成对抵消（N_new/N_new, 每变量恰出现 2 次）→ 恒等于 1, 与 LHS 绑定值无关 → unverifiable（原逻辑误绑 gmap 的 A_prefill=11 → 误判 fail）。
   - **条件分支内等式**: 同节点内该 LHS 被多个互斥场景分支赋了不同值（N45: FP16→0 / INT8→0 / INT4→1）→ 分支条件不可判定 → unverifiable 不强判。仍是检查点, n_cp 照常计, 总数不变。

## 每类伪影修后状态（T27 重跑, 121 检查点: 15 pass / 4 fail / 102 unv）

| 节点 | 伪影类 | 修前 | 修后 | 证据 |
|------|--------|------|------|------|
| N8 | 单位 bytes | fail (rel 100%) | **pass** | 33554432000 bytes ÷1e9 = 33.55 GB vs 33.5 GB, rel 0.16% |
| N103 | 单位 MB/s | fail (rel 99.9%) | **pass** | 614400 MB/s ÷1000 = 614.4 GB/s, rel 0% |
| N104 | 单位 MB/s | fail (rel 99.9%) | **pass** | 921600 MB/s ÷1000 = 921.6 GB/s, rel 0% |
| N127 | floor | fail (rel 49.6%) | **unverifiable** | N_max 同节点多分支（FP16→1, INT8→3）→ 条件分支不可判定 |
| N45 | 等式抽取 | fail (rel 20.2%) | **unverifiable** | N_streams 同节点多分支（0/0/1）→ 条件分支不可判定 |
| N72 | 恒等式 | fail (rel 90.9%) | **unverifiable** | N_new/N_new 变量成对抵消 → 恒等式无信息量 |

6/6 伪影全部脱离 fail（3 转 pass, 3 转 unverifiable）。

## 真错簇保持 fail 的证据（修后仍 fail, 未修过头）

| 节点 | 修后 | 证据 |
|------|------|------|
| N75 | **fail** (rel 14.5%) | E_prefill+E_decode=1280.2 vs 1497; E_prefill 三值冲突（0.217/217/441）, 1497 只跟 217 自洽 |
| N76 | **fail** (rel 7.8%) | 0.217×1.25×11+1280×1.25=1603 vs claim 1738, 字面算术差 8.4% |
| N171 | **fail** (rel 5.2%) | 441×1.429×11+1280×1.429=8761 vs claim 10538, 差 20% |

## 新 fail 总数与新 pass 数

- **新 fail 集合 = {N75, N76, N170, N171}**（4 个 = 预期 3-4 区间）。
- **N170 解释**（±N170 口径）: E_prefill 全局众数取 0.217（0.217×2 票 vs 441×1 票）→ actual=1347.6 vs 1738, rel 22.5% > 5% → fail。若按 N170 节点自己写的 441 口径: 441×1.05+1280×1.05=1818.6 ≈ 1819, rel 0.66% → pass。**N170 的归属取决于 E_prefill 多值冲突的消解口径**（众数=0.217 → fail; 节点局部=441 → pass）, 非本次修复引入, 属 E_prefill 三值冲突簇的遗留判定, 留待 L4 值绑定增强（符号定义链式求值）解决。
- **new_pass = 3**（检查点级 fail→pass 转换: N8/N103/N104 各 1 个检查点）。pass 总数 14→15（净 +1）: +3 新 pass, −2 是 N93 的两个检查点由 pass 转 unverifiable（见下）。
- **N93 说明**（非回归, 是第 3 类修复的正确外溢）: N93 的 FLOPS_used 在同节点有两个互斥分支（Batch=8→41, Batch=32→53.3）, 与 N45 同类（条件分支内等式）。修复前两条各自 pass（恰好自洽）, 修复后正确标 unverifiable（分支条件不可判定）。

## 回归与自检

- **L1/L2/L3 逐字段零回归**: 对照 mech-judge-T27-4.json（L1 0.954 / L2 0.6918/0.7568/0.7453）与 mech-judge-T26.json, 修后输出 L1_parseable/L1_per_node/L2_closure/L3a/L3b/L3c/summary 全部 SAME, 仅新增 L4 字段。
- **l4_injection_selftest**: T27 passed=True（扰动 E_decode×2 → N172 翻转, 尺子通电）。T26 passed=False 为**既有状态**（稀疏树 53 检查点 0 fail, 注入无下游可翻转, 修前修后一致, 非本次引入）。
- 5% 阈值未动; 树文件未动; s5_state_machine.py 未动; 零 LLM 调用。

## 备注
- 提交的 mech-judge-T27.json（无后缀）是更早代码版本的陈旧基线（L2 0.4231/0.4186/0.4286）, 任务书指定的回归基准是 mech-judge-T27-4.json（L2 0.6918/0.7568/0.7453）, 本回执以后者为准。
- fail 集合 {N75,N76,N170,N171} 中 N75/N76/N171 是树真错（必须 fail, 已保持）, N170 视 E_prefill 绑定口径（见上）。
