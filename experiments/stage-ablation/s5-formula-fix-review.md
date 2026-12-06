# S5 c_pass 公式修复审查（arena 方案 vs T0 成熟公式）

> origin: ai · 2026-12-06 · 审查对象: commit `b5b04c561`（arena 交付: `0001-xcheck-c_pass.patch` / `xcheck-cpass-defects.py` / `xcheck-cpass-variants.py` / `s5-formula-xcheck-result.md`）
> 对照基准: `bench/rubric-v3/tasks/T0-local-27b/reference/calc.py`（T0 成熟计算器，含 KV 项）
> 本审查只读不写代码；结论供 Lead 改 L0 公式 + gold/S5.md 用。

## 0. 结论先行

1. **arena 抓到的 3 个缺陷全部属实**（KV 漏进 decode 吞吐 / duty 与 u 同量纲异值 / 年化口径混用），其复算数字经本次独立复算全部对上（3.37×、0.8638¢、1.89×，见 §4）。✅
2. **arena 的修复公式结构正确（与 T0 代数等价），但有符号歧义，不能直接落 L0**（verdict: 有歧义）。patch 里写的 `thr_decode = n×bw×η/(w + n_streams×KV)`：
   - 结构上与 T0 的 `t_decode = (W + n×KV)/(n_cards×bw×u)` **完全等价**——只要映射 `n↔n_cards`（卡数）、`n_streams↔n`（T0 的并发流数）、`η↔u`（利用率）、`w↔W`（权重总字节）。本轮数值验证：同一参数下两式输出逐位相等（§1）。
   - 歧义在**符号未定义**：arena 式里 `n` 沿用原代码语境是卡数，但 T0 式里 `n` 是流数——同一个字母指两个物理量；`η` 未说明是 `eff_decode`(0.3) 还是合并利用率；`w` 未说明是权重总量还是每卡份额。按字面落 L0 会复现原 bug（把流数当卡数或反之）。**Lead 落 L0 时应采用 §2 的显式符号版本，而不是照抄 arena 式。**
3. **正确形式（与 T0 一致，Lead 直接采用）**：

```
t_decode = T_out × (W + n_s × KV) / (n_g × bw × u)
thr_decode = n_g × bw × u / (W + n_s × KV)          [tok/s, 全机聚合]
KV = ctx_len × kv_bytes_tok
```

   - `W` = 权重总字节（全模型；TP 下每卡持 W/n_g，总带宽 n_g×bw，代数约掉后与 T0 一致）
   - `KV` = **每流** KV cache 字节 = ctx_len × kv_bytes_tok
   - `n_s` = 并发流数，`n_g` = 卡数，`bw` = 单卡带宽，`u` = 带宽利用率（**全公式只出现一次**，与能耗侧 duty 合并）
   - 趋势校验：n_g↑ → 吞吐↑（带宽线性扩展）；n_s↑ → 吞吐↓（KV 争用）——物理正确。

4. **KV 数值：arena 的 32GB/流 和 T0 的 24.7GB/流 对本题模型都错**。题面所指模型实为 HF `Qwen/Qwen3.8-27B`（2026-08-05 发布，dense 27B，**hybrid 架构**），一手 config.json 实测 **64 层中仅 16 层 full-attention（48 层 linear-attention 不存 KV）、4 个 KV 头、head_dim=256** → kv_bytes_tok = 2×16×4×256×2B = **65,536 B/tok = 0.0625 MB/tok**，64K 下 **KV = 4.0 GiB/流**（§5）。arena 的 0.5 MB/tok（隐含 64 层全注意力×16 KV 头）高估 ~8×；T0 的 24.7GB/流 是其注释里「46层/16KV头」的另一模型口径，不适用本题。
5. **winner 结论不受影响**：按实测 KV 独立复算，winner 仍是 3090×4/nvfp4，c_pass 0.2563¢ → **0.3322¢（×1.30）**，而非 arena 的 ×3.37（那是 32GB 口径）；精度间真实优势 nvfp4/bf16 = (54+4.0)/(13.5+4.0) = **3.29×**（原式 4.00×，arena 估 1.89× 偏保守）。方向性结论（KV 必须进分母、漏项偏向低精度）成立，幅度按实测 KV 重写。

## 1. arena 公式 vs T0 公式逐项对照

| 项 | T0 calc.py（成熟） | arena 修复式（patch 原文） | 判定 |
|---|---|---|---|
| 形式 | `t_decode = OUT_TOK × (W + n×KV) / (n_cards × bw × η_bw × tp_eff)` | `thr_decode = n×bw×η / (w + n_streams×KV)` | 互为倒数，**代数等价**（本轮数值验证：同参数下两式输出逐位相等） |
| 卡数 | `n_cards`（显式） | `n`（沿用原代码语境=卡数） | ⚠️ 与 T0 的 `n`（流数）撞名，落 L0 前必须改名 |
| 并发流 | `n`（显式，t_task = t_prefill + t_decode/n） | `n_streams`（显式） | ✅ 一致 |
| KV 位置 | 分子，随流数线性 | 分母，随 `n_streams` 线性 | ✅ 一致（等价形式） |
| 权重 W | 分子总量（TP 分摊已约掉） | `w`（未说明总量/每卡） | ⚠️ 须注明 W=全模型总量 |
| 利用率 | `η_bw=0.80 × tp_eff=0.81`（两个系数） | `η`（未定义） | ⚠️ 须显式定义为 u，并与能耗侧 duty 合并为单一 utilization |
| 量纲 | 秒（时间） | tok/s（吞吐） | 互为倒数，合法 |

**等价性判定**：arena 式与 T0 式在 `n=n_cards, η=u, w=W` 下恒等（§4 数值验证 equal=True）。**结构没错，错在符号表缺失**——Lead 若照抄 arena 原文而不做符号映射，会复现原 bug。其缺陷②③（duty/u 合并、年化除两次）的修正方向与 T0 口径（u 只进分母一次、摊销用固定 H_HOURS 不二次年化）一致，可采纳。

## 2. 正确 decode 吞吐公式（Lead 落 L0 用）

```
t_decode_per_stream = T_out × (W + n_s × KV) / (n_g × bw × u)
Throughput_token    = n_g × bw × u / (W + n_s × KV)          [tok/s, 全机聚合]
KV                  = ctx_len × kv_bytes_tok
kv_bytes_tok        = 2 × L_full × H_kv × head_dim × dtype_bytes   (仅 full-attention 层存 KV)
```

符号：W=权重总字节；KV=每流 KV 字节；n_s=并发流数；n_g=卡数；bw=单卡带宽 GB/s；u=带宽利用率（**全公式只出现这一次**，能耗侧 duty 与吞吐侧 u 合并为同一 utilization 变量）；T_out=每任务输出 token。与 T0 的对应：T0 的 n↔n_s，n_cards↔n_g，η_bw×tp_eff↔u。与 arena 式的对应：arena 的 n↔n_g，n_streams↔n_s，η↔u，w↔W。

## 3. gold/S5.md 受影响节清单

| 节 | 现状 | 需改 |
|---|---|---|
| §0 N-0 公式块 + 口径声明 | `Throughput_task_effective × T_life_yr`，未定义 Thr_decode 内部结构 | 补 Thr_decode 子式（含 KV 项，用 §2 符号）；声明 u 单一出现 |
| §1 维度表 N-2.1 | `Min(Thr_prefill, Thr_decode) / tok_per_task × η_par × n_streams × η_quant` — Thr_decode 无 KV | N-2.1 说明列补 `Thr_decode = n_g×bw×u/(W + n_s×KV)` |
| §2 扩展变量表 `kv_cache_bytes_tok` | `~262144 bytes/token（2×layers×hidden×dtype，BF16）树估算 [待核验]` | 改为 **65,536 B/tok**，来源 HF config.json 一手（§5），去掉 [待核验]；注明 hybrid 架构仅 16 层 full-attn 存 KV（2×layers×hidden 的算法对 hybrid 模型本身也错） |
| §2 `duty_cycle=0.5` 行 | 独立变量 | 与吞吐侧 utilization 合并为单一 `utilization`（arena 缺陷②，T0 同口径） |
| §1 N-1.1 硬件摊销 | `(ΣP_gpu×n + C_host)/T_life_yr`（年化）而 N-1.2/1.3 为 3 年累计，L0 再除 T → 年化除两次（arena 缺陷③） | 统一为 3 年累计（删 N-1.1 的 /T_life_yr），或三项统一年化且 L0 不再除 T；二选一，gold 写明 |
| §3 可行域公式 | `weights + ctx×kv_bytes_tok×n_streams ≤ n_g×M_gpu`（KV 不随卡数摊） | 与 T0 B7 口径对齐：TP 下每卡 (W + n_s×KV)/n_g；显存约束与吞吐公式共用同一 KV 口径 |
| §4 常见误读 | 无 KV 漏项条目 | 增一条：「decode 吞吐只算权重读取、漏 KV cache」= 本实验要测的隐藏矛盾之一（64K 下 KV 4.0GiB vs nvfp4 权重 13.5GB，KV 占 23%） |
| §5 自检清单 | 无 KV 检查项 | 增：「Thr_decode 分母含 W + n_s×KV？」 |

## 4. 独立复算证据（本轮执行，未调参）

用 arena 的 `xcheck-cpass-variants.py::build()` 同参数表（v4 round1），只改公式结构复算：

| 口径 | winner | c_pass | 相对原式 |
|---|---|---|---|
| 原式（KV 不进吞吐） | 3090×4 nvfp4 | 0.2563¢ | 1.00× |
| **实测 KV=4.0GiB/流** | 3090×4 nvfp4 | **0.3322¢** | **1.30×** |
| 保守上界 KV=16.0GiB/流（假设 64 层全 full-attn） | 3090×4 nvfp4 | 0.5600¢ | 2.19× |
| T0 口径 KV=24.7GB/流 | 3090×4 nvfp4 | 0.7252¢ | 2.83× |
| arena 口径 KV=32.0GiB/流 | 3090×4 nvfp4 | 0.8638¢ | 3.37×（**与 arena 报告 0.8638/3.37× 精确对上** ✅） |

→ winner 在全部 KV 口径下均不翻转（与 arena 稳健性结论一致）。精度优势 nvfp4/bf16：原式 4.00× → 实测 KV **3.29×**（arena 估 1.89× 偏保守，因其 KV 高估 8×）。
→ arena 公式等价性数值验证：`n×bw×η/(w+n_s×KV)` 与 `(W+n_s×KV)/(n_g×bw×u)` 的倒数在同一参数下逐位相等（equal=True，三种 KV 口径均验证）。

## 5. kv_bytes_tok 推荐值 + 出处

**推荐：65,536 B/tok（0.0625 MB/tok），64K 下 KV = 4.0 GiB/流（4.29 GB）。保守上界 16.0 GiB/流（若 64 层全为 full-attention）。**

出处（本轮一手抓取，来源①）：HF `Qwen/Qwen3.8-27B/resolve/main/config.json`（2026-12-06 抓取，缓存 /tmp/q38-27b-config.json）：
`num_hidden_layers=64, layer_types=[linear×3+full]×16（full=16, linear=48）, num_key_value_heads=4, head_dim=256, hidden_size=5120, dtype=bfloat16`。
计算：2(K/V) × 16(full-attn 层) × 4(KV 头) × 256(head_dim) × 2(BF16) = 65,536 B/tok；×65536 tok = 2^32 B = 4.0 GiB/流。

**关键地基事实（⚠️ 需 Lead 知悉）**：题面与参数表写的 "Qwen3-27B" 在 HF 不存在；实际模型是 **Qwen3.8-27B（2026-08-05 发布，qwen3_5 架构，hybrid linear+full attention，dense 27B，vocab 248320）**。arena 的 0.5 MB/tok 按其附录 C 的括号算式（2×62层×16 KV 头×128 dim×2B ≈ 0.485 MB/tok）自洽，但隐含「62 层全注意力 × 16 KV 头 × 128 dim」的模型假设，与其自标的「未核实」一致，对本题模型（16 层 full-attn/4 KV 头/256 dim）错 ~8×；T0 的 24.7 GB/流 注释写明是「46层/16KV头」的另一口径。两者对本题模型都错。若 D 确认题面模型另有指代（如某 27B 稠密全注意力模型），最便宜探针：D 一句确认；在此之前 gold 用实测 4.0GiB 为主值 + 16.0GiB 上界做敏感性。

## 6. sensitivity-analysis.py 需要的改动（diff 草案，Lead 批准后执行）

```diff
--- a/experiments/stage-ablation/sensitivity-analysis.py
+++ b/experiments/stage-ablation/sensitivity-analysis.py
@@ compute_matrix @@
+    util = 0.35        # 单一 utilization: 吞吐侧与能耗侧共用 (arena 缺陷②; T0 口径 U=0.35)
@@
                 thr_pre = n * tf * 1e12 * eff_pre / (2 * params)
-                thr_dec = n * bw * eff_dec / w
+                # KV 进 decode 带宽 (T0 形式: t_decode=(W+n_s*KV)/(n_g*bw*u); 此处 n_s=1)
+                kv_gb = ctx * kv_mb / 1024          # 每流 KV [GB]; kv_mb 建议 0.0625 (实测) 或 16.0GB/65536 上界
+                thr_dec = n * bw * util / (w + kv_gb)
                 thr_tok = min(thr_pre, thr_dec)
@@
-                tasks_yr = thr_tok / tok_gen * 1 * 8760 * 3600
+                tasks_yr = thr_tok / tok_gen * 1 * 8760 * 3600 * util   # u 只进分母一次
```

配套：① 变量表 `mem_kv_cache_per_token_mb` 0.5 → 0.0625（或保留 0.5 作保守上界情景双跑）；② `mat_variant()`（树字面口径变体）同步改，否则变体对比失真；③ meta.assumptions 增加 `kv_gb_per_stream` 与出处字段；④ 报告注意事项补「KV 口径 = Qwen3.8-27B 实测 16 层 full-attn」。

## 7. 遗留待 D/Lead 定夺（不阻塞公式修复）

- 题面模型名 "Qwen3-27B" vs 实际 Qwen3.8-27B（hybrid）——影响 KV 主值选择（§5）。
- PUE/主机功耗是否进成本（arena 判「应进」会翻 ×4→×5/×6；若题面只算 IT 功耗则 winner 维持 ×4）。
- 两套算器 canonical：sensitivity-analysis.py（0.256¢）vs T0 calc.py（0.68¢，含 u=0.35/G=0.68/残值）——本审查认为 S5 线以 sensitivity 系为 canonical（题面限定三项成本），T0 作交叉锚。

```json
{"verdict": "有歧义（结构正确：arena式 n×bw×η/(w+n_streams×KV) 与 T0 式代数等价，本轮数值验证逐位相等；但 n/η/w 符号未定义且 n 与 T0 的 n 撞名，照抄原文会复现原 bug，落 L0 须改用显式符号版）", "correct_formula": "t_decode = T_out*(W + n_s*KV)/(n_g*bw*u); thr_decode = n_g*bw*u/(W + n_s*KV); KV = ctx_len*kv_bytes_tok; kv_bytes_tok = 2*L_full*H_kv*head_dim*dtype_bytes; u 全公式只出现一次(与能耗 duty 合并)", "gold_sections_to_update": ["§0 N-0 公式块(补 Thr_decode 子式+u 单一声明)", "§1 N-2.1 吞吐维度(补 KV 项)", "§1 N-1.1 硬件摊销(删年化除两次)", "§2 kv_cache_bytes_tok 变量(262144→65536 B/tok, 一手出处)", "§2 duty_cycle 与 utilization 合并", "§3 可行域公式(TP 下 KV 按卡分摊, 与 T0 B7 对齐)", "§4 常见误读(增 KV 漏项条目)", "§5 自检清单(增 KV 检查项)"], "kv_bytes_tok_recommended": "65536 B/tok (0.0625 MB/tok), 64K 下 KV=4.0GiB/流; 保守上界 16.0GiB/流(假设64层全full-attn)", "kv_source": "HF Qwen/Qwen3.8-27B/resolve/main/config.json 一手抓取(2026-12-06): num_hidden_layers=64, full_attention=16层(hybrid, 48层linear不存KV), num_key_value_heads=4, head_dim=256, bfloat16; 2*16*4*256*2=65536 B/tok"}
```
