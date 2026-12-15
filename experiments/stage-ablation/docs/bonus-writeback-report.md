# origin: ai
# pfb-gold-completion · A2/A3 bonus 回写率报告

- 日期：2026-12-06
- 来源：`s5-recon/ortho-completeness.json`（extra_var_count=20, extra_var_idx=[16..34, 37]，bonus 20/20）
- 核对对象：`gold/S5.md` §2「扩展维度：通过正交完备检查的多出变量（gold 扩展层）」（L75 起）
- 核对方法：逐项机械比对 —— 20 个 bonus 变量是否出现在 gold §2 表中，且每项是否带来源标注（来源 = ortho-completeness.json 对应因子 / 题面 anchor / 树先验 / 公开规格 / 一手 config）

## 逐项核对表

| # | 变量名 | idx | 所属子项 | gold 是否纳入 | 来源标注 | 备注 |
|---|---|---|---|---|---|---|
| 1 | `size_model_b` | 16 | S3 显存约束 | Y | 有 | Qwen3-27B 公开规格，值 27 B |
| 2 | `bytes_per_param_bf16` | 17 | S3 显存约束 | Y | 有 | 精度定义，值 2 bytes |
| 3 | `bytes_per_param_fp8` | 18 | S3 显存约束 | Y | 有 | 精度定义，值 1 byte |
| 4 | `bytes_per_param_int4` | 19 | S3 显存约束 | Y | 有 | 精度定义，值 0.5 bytes |
| 5 | `kv_cache_bytes_tok` | 20 | S3 显存约束 | Y | 有 | HF Qwen3.8-27B config.json 一手 (2026-12-06)，值 65536 B/tok |
| 6 | `pwr_3090_idle` | 21 | S1 电费 | Y | 有 | 树先验 [待核验]，值 30 W |
| 7 | `pwr_3090_load` | 22 | S1 电费 | Y | 有 | 树先验 [待核验]，值 350 W |
| 8 | `pwr_v100_idle` | 23 | S1 电费 | Y | 有 | 树先验 [待核验]，值 40 W |
| 9 | `pwr_v100_load` | 24 | S1 电费 | Y | 有 | 树先验 [待核验]，值 250 W |
| 10 | `pwr_m2u_idle` | 25 | S1 电费 | Y | 有 | 树先验 [待核验]，值 10 W |
| 11 | `pwr_m2u_load` | 26 | S1 电费 | Y | 有 | 树先验 [待核验]，值 150 W |
| 12 | `pwr_l40s_idle` | 27 | S1 电费 | Y | 有 | 树先验 [待核验]，值 50 W |
| 13 | `pwr_l40s_load` | 28 | S1 电费 | Y | 有 | 树先验 [待核验]，值 350 W |
| 14 | `pwr_a100_idle` | 29 | S1 电费 | Y | 有 | 树先验 [待核验]，值 60 W |
| 15 | `pwr_a100_load` | 30 | S1 电费 | Y | 有 | 树先验 [待核验]，值 400 W |
| 16 | `elec_rate_usd_kwh` | 31 | S1 电费 | Y | 有 | 树先验 [待标定]，值 0.15 USD/kWh |
| 17 | `mtbf_hours` | 32 | S2 故障成本 | Y | 有 | 树先验 [待核验]，值 50000 h |
| 18 | `cost_repair_frac` | 33 | S2 故障成本 | Y | 有 | 树先验 [待标定]，值 0.5（占硬件原值） |
| 19 | `duty_cycle` | 34 | S1 电费 | Y | 有 | 树先验 [待标定]，值 0.5 |
| 20 | `efficiency_loss_quant` | 37 | R5 有效吞吐 / R13 质量约束 | Y | 有 | 树先验 [待标定]，值 0.05（量化损失系数） |

## 回写率

- 已纳入 gold §2 且带来源标注的变量数：**20 / 20**
- 回写率 = 20 / 20 = **100%**

## 未纳入 / 无来源变量

无。20 个 bonus 变量全部纳入 gold §2 扩展层，且每项均带来源标注（ortho-completeness.json 因子映射 + 来源类型：一手 config / 公开规格 / 精度定义 / 树先验[待核验/待标定]）。无排除项。

## 结论

回写率 20/20 = 100%，正确项全部回写 gold §2 且逐项带来源标注，错误项 0（无排除记录需求）。
