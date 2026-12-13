# formula-full.md — L 公式全展开 + 21 变量表（S2 产出 · 2026-12-14）

# origin: ai

## 1. 目标函数 L 全展开

锚定 gold 树根 N-0：`c_pass = c_hour / (u × λ_raw × G_pass)` [② bench/gold/tree.json]

取倒数得性价比目标函数（越大越好）：

```
L = 1/c_pass = u · λ_raw · G_pass / c_hour    [通过任务/¢]
```

其中：

```
λ_raw = 3600 / t_task                         [tasks/h]
t_task = t_prefill + t_decode / n             [gold tree N-3]
t_prefill = F_pre / FLOPS_eff                 [s]
t_decode = n_out / μ                          [s, per stream]
μ = decode_rate = BW_eff / bytes_per_step     [tok/s/stream]
bytes_per_step = W_bytes + n · KV_per_stream  [无 cascade, X4 声明]
W_bytes = N · b_w                             [B]
KV_per_stream = kv_per_token · S              [B]
kv_per_token = 2 · n_layers · n_kv_heads · d_kv · b_kv  [B/token]
F_pre = U_new · (2N + 4·L·d·S)               [FLOPs, 修正A]
U_new = (1−h) · S                             [新 token 数]
FLOPS_eff = FLOPS_peak · MFU                  [FLOPs/s]
BW_eff = HBM_BW_total · BE                    [B/s]
c_hour = (CapEx − Residual)/T + P_draw·$/kWh + (1/MTBF)·(c_repair + c_downtime)
```

**修正 A**（v2 §0）：prefill attention 对全 S 而非新 token 数——每个新 token 仍对全 seq_len（含命中前缀）做 QK^T + AV。FFN 段 ∝ 新 token 数（前缀 KV 复用免重算），attention 段 ∝ 新 token 数 × 全 S。[② formula-7x24-v2.md]

**修正 B**（v2 §0）：prefill/decode 共享算力，引入资源分配系数 α ∈ [0,1]。联合约束下 P_sustained 是 α 最优分配的联合吞吐。[② formula-7x24-v2.md]

## 2. X3 调度形态声明（正面处理分歧）

X3 交叉验证结论：PARTIAL——方向 CONFIRMED（独立 min 高估），但精确联合约束形态两族分歧。[② xcheck-b1-formula-skeleton-20261214.json]

**本公式采用形态 B（同 step 融合，chunked prefill + decode 混合 batch）**，理由：

1. 题面场景 = 7×24 连续 batch，vLLM chunked-prefill 是标准调度策略，prefill 与 decode 在同一 step 混合执行
2. 形态 B 是超集：包含二维联合算力+带宽约束 + HBM 显存容量闭环
3. 形态 A（分时复用调和相加）是形态 B 的下界特例，保守但非最优

**v2 骨架缺项补齐**（X3 回执指出 v2 只写算力联合约束"在系统建模上不合格"）：

```
完整联合约束（形态 B）:
  算力: λ_p · F_pre/S + n · 2N ≤ α · FLOPS_eff
  带宽: n · W_bytes + n · KV_per_stream ≤ (1−α) · BW_eff   [无 cascade]
  显存容量闭环: W_bytes + n · KV_suffix + KV_prefix_pool + M_act ≤ VRAM_total
  其中 KV_prefix_pool = h·S · kv_per_token (共享一份)
       KV_suffix = (1−h)·S · kv_per_token (per stream)
```

α* = 让算力约束与带宽约束同时紧的互补松弛点（一般 α* < 1）。[③ 待核验：需调度器实测]

## 3. 基础变量表（21 变量）

### 性能组（10）

| 变量 | 含义 | 正典值/来源 | 标签 |
|------|------|-------------|------|
| N | 模型参数量 | 27e9 [② q0-deploy-27b.txt] | ② |
| d | d_model | 4096 [② 任务卡硬边界5] | ② |
| n_layers | 层数 | 60 [② 任务卡硬边界5] | ② |
| d_kv | 每 KV head 维度 | 128 [② 任务卡硬边界5] | ② |
| n_kv_heads | KV head 数 | 8 [② 任务卡硬边界5] | ② |
| b_w | 权重字节/参数 | 0.5 (INT4) [② 任务卡硬边界5] | ② |
| b_kv | KV 字节/元素 | 1 (FP8) [② 任务卡硬边界5] | ② |
| S | 上下文长度 | 65536 (64K) [② q0-deploy-27b.txt] | ② |
| h | prefix 命中率 | 0.9 (token-hit) [② q0-deploy-27b.txt 90:9:1] | ② |
| FLOPS_peak | 峰值算力 | 硬件相关，见 §4 | ③ |

### 成本组（9）

| 变量 | 含义 | 正典值/来源 | 标签 |
|------|------|-------------|------|
| CapEx | 一次性资本 | 硬件相关，见 §4 | ③ |
| Residual(T) | 残值 | 硬件相关 | ③ |
| P_idle | 空闲功耗 | 硬件相关 | ③ |
| P_peak | 峰值功耗 | 硬件相关 | ③ |
| ρ | 负载率 | 1.0 (7×24) [② q0-deploy-27b.txt] | ② |
| $/kWh | 电价 | 硬件/地区相关 | ③ |
| MTBF | 平均故障间隔 | 硬件相关 | ③ |
| c_repair | 维修成本 | 假设 | ③ |
| c_downtime | 停机成本 | 假设 | ③ |

### 结构参数（2）

| 变量 | 含义 | 正典值/来源 | 标签 |
|------|------|-------------|------|
| T | 持有期 | 假设（3 年） | ③ |
| α* | 最优资源分配 | 调度器决定 | ③ |

### 派生结构变量（非独立，由上推导）

| 变量 | 公式 | 标签 |
|------|------|------|
| W_bytes | N · b_w | ② |
| kv_per_token | 2·n_layers·n_kv_heads·d_kv·b_kv | ② |
| F_dec | 2N + 4·L·d·S | ③ 推导 |
| F_pre | (1−h)·S·(2N + 4·L·d·S) | ③ 推导 |
| B_max | floor((VRAM−W−overhead)/KV_per_stream) | ③ 推导 |
| G_pass | 任务通过率 | ③ 假设 |
| u | 利用率 | ② (=1, 7×24) |
| n | 并发流数 | ③ (受 B_max 约束) |

**kv_per_token 修正**：v2 文档 §2.4 写 `2·n_layers·d_kv·b_kv`（缺 n_kv_heads），正确为 `2·n_layers·n_kv_heads·d_kv·b_kv`。Lead 敏感性脚本与 X8 均用正确版。[① s2-compute.py 验证]

## 4. 正典 27B 代入实跑（4×V100 强制候选）

硬件配置来源：X9 外查 2026 中国市场 [② xcheck-b3-arch-hardware-20261214.json] + 任务卡 [② TASK-T0-COST-PERF-cc.md]

```python
# 运行: python3 tasks/T0-COST-PERF-result/s2-compute.py
# 完整输出见脚本；关键结果：

# 模型派生量
W_bytes = 13.5 GB          # N·b_w = 27e9×0.5
kv_per_token = 122880 B    # 2×60×8×128×1 (修正版)
KV_per_stream = 8.053 GB   # @S=65536
F_dec = 118.42 GF/token    # 2N + 4·L·d·S = 54 + 64.42
F_pre = 0.7761 PF          # U_new×(2N+4·L·d·S), U_new=6554
B_max(无共享) = 6          # (64−13.5−2)/8.053
B_max(prefix共享容量) = 51 # 容量闭环后

# 4×V100 硬件
HBM_BW_total = 3600 GB/s   # 4×900 [② X9]
FLOPS_peak = 448 TFLOPS    # 4×112 FP16 tensor [③ datasheet]
MFU = 0.30                 # [③ 假设]
BE = 0.80                  # [③ 假设, X8 反推≈0.804]

# 性能
n_batch = 16
bytes_per_step = 142.35 GB # W + 16×KV (无cascade, X4)
decode_rate = 20.23 tok/s  # BW_eff/bytes_per_step ≥ 20 PASS
t_prefill = 5.775 s
t_decode = 32.72 s
t_task = 7.820 s
λ_raw = 460.38 tasks/h

# 成本 (4×V100)
CapEx = ¥6000              # 4×¥1000 + ¥2000 host [② X9 + ③ host]
T = 3年 = 26280 h
P_draw = 1200 W            # [③]
电价 = ¥0.6/kWh            # [③]
C̄(T) = ¥0.9683/h

# L
G_pass = 0.64              # [③ 假设, X8 反推]
L = 3.04 通过任务/¢(分)
c_pass = 0.329 ¢/通过任务
```

## 5. X8 冻结锚点对账

X8 来源：任务卡冻结给定值（X8 机械核验 8/8 tests），对照用勿重算。[② TASK-T0-COST-PERF-cc.md]

| 量 | X8 锚点 | 本推导 | 比值 | 判定 |
|----|---------|--------|------|------|
| F_dec | 189.0 GF/token | 118.42 GF/token | 0.627 | ≠ 分歧 |
| F_pre | 1.0462 PF | 0.7761 PF | 0.742 | ≠ 分歧 |
| n | 16 | 16 | 1.000 | ≈ 一致 |
| decode | 20.32 tok/s [② X8] | 20.23 tok/s [① s2] | 0.996 | ≈ 一致 |
| λ_raw | 743.37 /h | 460.38 /h | 0.619 | ≠ 分歧 |
| c_hour | ¥1.0329/h | ¥0.9683/h | 0.937 | ≈ 近似 |
| L | 4.6059 通过/¢ | 3.04 通过/¢ | 0.661 | ≠ 分歧 |
| ¢/pass | 0.2171 | 0.329 | 1.514 | ≠ 分歧 |

**一致项分析**：

- **decode 20.23 ≈ 20.32**（比值 0.996）：带宽模型完全吻合——W + n×KV_per_stream（无 cascade）、kv_per_token=122880（含 n_kv_heads）、BE≈0.80。这是本推导最强的外部验证点。[① s2-compute.py]
- **c_hour ¥0.968 ≈ ¥1.033**（比值 0.937）：成本结构吻合（摊销+电费主导），差异来自功耗/电价假设微调。[① s2-compute.py]
- **X8 自洽性**：L = 1×743.37×0.64/1.0329 = 4.606 通过/¢ ✓；¢/pass = 1/4.6059 = 0.2171 ✓。[① s2-compute.py]

**分歧项分析**：

- **F_dec 118.4 vs 189.0 —— 已裁决（Lead 2026-12-14）**：根因 = 架构参数差异，非公式错误。X8 锚点 189.0 来自 arena agent `model.py`（commit 1520f381，源码注释"Synthetic inputs, not benchmarking or procurement data"），其架构假设 64 层/64 query 头（QWIDTH=8192）；本推导 60 层/32 头（d=4096）。attention 项比值 = (64/60)·(8192/4096)·(64000/65536) = 2.083 [① 手算+agent model.py 实跑]。题面不指定架构（两侧均为 ③ 类假设）。详见 `x8-anchor-adjudication.md`。[② 裁决文件]
- **F_pre 0.776 vs 1.0462 PF**：同根因（架构参数）+ prefill 公式口径（agent 对全 C 重算 vs 本推导 U=(1−h)·S 新 token 对全 S）。[② 裁决文件]
- **λ_raw 460 vs 743**：主因 = t_prefill 差异（本推导 5.775s vs X8 隐含 ~2.87s）。本推导 MFU=0.30 保守；X8 隐含 MFU≈0.81（448 TF peak × 0.81 = 363 TF eff）。MFU 是 ③ 类假设，S3 敏感性将扫描。[③ 待核验]
- **L 3.04 vs 4.61**：由 λ_raw 差异传导。若用 X8 的 λ_raw=743.37 代入本推导成本结构：L = 743.37×0.64/0.9683 = 491 通过/¥ = 4.91 通过/¢（与 X8 的 4.61 差 6%，来自 c_hour 假设差异）。[① s2-compute.py]

**结论**：本推导与 X8 在带宽模型（decode rate）和成本结构（c_hour）上吻合；FLOPs（F_dec/F_pre）分歧**已裁决**（Lead 2026-12-14，`x8-anchor-adjudication.md`）：根因 = 架构参数差异（agent 64 层/64 头 vs 本推导 60 层/32 头），非公式错误。S3 敏感性需覆盖 MFU 和**架构假设**不确定性（T0 研究贡献点：架构欠定 → L 敏感 1.6×）。

## 6. X1/X2/X4/X5 含义纳入

### X1（CONFIRMED）：GQA attention FLOPs 按 query 头宽计

F_attn = 4·L·(n_q·d_h)·S = 4·L·d·S（d = n_q·d_h = 4096）。KV 头数 n_kv 只决定 cache 容量与读取带宽，不减少 attention FLOPs。本公式已采用。[② xcheck-b1]

### X2（CONFIRMED）：90:9:1 是 token 比例 ≠ 请求命中率

- h=0.9 是 token-hit（前缀内部免重算），不是 request-hit（请求级缓存命中）
- 交叉注意力项 4·L·d·U·P 必须保留（U=新 token, P=前缀 token）——本公式 F_pre 中 attention 对全 S 已包含此项
- 命中后 KV 仍从 HBM 读回，带宽成本不消失——本公式 bytes_per_step 含 n×KV_per_stream（无 cascade 时全量读）
- chunked prefill 下每 chunk 重读前缀 KV（带宽开销），本公式未建模（S4 前沿项）

[② xcheck-b1]

### X4（CONFIRMED）：共享 KV 带宽节省取决于 kernel

- 本公式声明：**无 Grouped-Prefix kernel**（V100 fork 不支持 FlashInfer Cascade）
- 带宽按 B·L_p 计（每流全量读 KV），容量按 L_p 计（prefix 共享一份）
- 即：B_max 用容量共享（51），decode 带宽用无共享（142.35 GB/step）[① s2-compute.py]
- 若未来 kernel 支持 cascade：bytes_per_step 降为 W + KV_prefix + n×KV_suffix，decode rate 提升

[② xcheck-b2]

### X5（CONDITIONAL）：G_pass = 1/G 只在平稳 iid 下成立

- 本公式用 G_pass = 0.64 [③ 假设]，来源 = X8 反推值，非实测
- 必须声明：(i) G 来源 = 假设 (ii) 重试策略 = 未定 (iii) 确定性错误占比 = 未知 ③ 类
- 敏感性方向：G_pass 从 0.64 降到 0.5 → L 降 22%；升到 0.8 → L 升 25% [① s2-compute.py 推导]
- INT4 在 V100（无原生 FP8）上的质量通过率 vs 4090 = 分歧 #6，S4 前沿项

[② xcheck-b2]

### X6（CONFIRMED）：可靠性用竞争风险 hazard 相加

- C̄(T) 故障项 (1/MTBF)·(c_repair+c_downtime) 是简化（恒定 hazard）
- 正确框架：Weibull/Lognormal 竞争风险 h_total(t) = Σh_i(t)
- 可用度 A 只进分母（有效吞吐折扣），不进分子
- S4 前沿项：热疲劳 Coffin-Manson + EM Black → 磨损悬崖 → TCO 链路

[② xcheck-b2]

## 7. S2 验证点自检

| 验证点 | 状态 | 证据 |
|--------|------|------|
| L 可代入算出数值 | ✓ | s2-compute.py 实跑，L=3.04 通过/¢（本推导）；X8 锚点 L=4.6059 自洽验证通过 |
| 变量表每行带来源 | ✓ | §3 表 21 变量 + 8 派生变量，每行有 [①]/[②]/[③] 标签 |
| xcheck X1-X3 回执过 | ✓ | b1 回执存在（X1 CONFIRMED, X2 CONFIRMED, X3 PARTIAL→形态 B 声明+缺项补齐） |

## 8. 与参考基线差异声明

本推导独立于 Lead 参考基线（formula-7x24-v2.md + lead-sensitivity-analysis.py）：

- **一致**：修正 A（attention 对全 S）、修正 B（α 共享算力）、C̄(T) 结构、B_max 公式
- **修正**：kv_per_token 含 n_kv_heads（v2 文档缺，Lead 脚本对）
- **分歧**：F_dec/F_pre 与 X8 锚点不一致（§5 详述）；Lead 脚本 in_per_out=10×(1−h)=1 与题面 9:1 不符（本推导用 U=(1−h)·S=6554, n_out=S/99≈662）
- **补齐**：X3 形态 B 完整联合约束（算力+带宽+显存容量闭环），v2 骨架只有算力约束