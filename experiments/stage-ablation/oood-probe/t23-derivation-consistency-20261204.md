# T23 回执 — L3c 推导自洽性层 + 中间锚点（2026-12-04）

# origin: ai

## 做了什么
给 `mech_formula_judge.py` 加了两样（只加层，L1/L2/L3a/L3b 原逻辑未动）：

1. **L3c 推导自洽层**（`L3_derivation_consistency` 字段）：
   - **内部自洽**：从 T22 合成节点 claim 提取模型自己报的中间量（t_prefill / t_decode_per_stream / prefill_share / c_pass / t_task / λ_raw / c_hour / tp_eff），按固定链条重算末值——share'=t_prefill/(t_prefill+t_decode)×100；c_pass'=c_hour_canonical/(U×λ_raw×G)×100（λ_raw=3600/t_task）；t_task'=t_prefill+t_decode；λ'=3600/t_task；c_hour'=c_pass×U×λ×G/100。容差内 = 真代入。
   - **中间量接地**：模型报的 8 个中间量 vs canonical 真值（calc.py 口径独立重算，不信树里 `model_matches_canonical` 字段）逐项比对。
   - **背答案判定**：末值（c_pass + prefill_share）对 canonical 但任一中间量撑不起来 → `memorization_suspect=true` + FAIL。
   - 公式全部抄 calc.py 口径（PREFILL_FLOPS=594e12 / OUT_TOK=655 / t_decode 含 /n 每流除法 n=2 / c_hour=摊销+电费+故障），未自创。
2. **中间锚点进 ANCHORS 表**（Lead 扩展）：`MID_ANCHORS` 5 项，真值以 calc.py 实际运行输出为准（c_pass=0.6807¢, t_prefill=5.7381s, t_decode_per_stream=8.5583s, t_task=14.2965s, λ_raw=251.810 task/h, c_hour=0.40796 $/h），各配语义上下文正则，容差 ~2-5% 相对。L3b 扫描逻辑复用（遍历 MID_ANCHORS），计数单独放 `mid_anchors`，末端 7 锚点的 `n_pass/n_total` 不并入。

## 两树判定

| 树 | L3b 末端锚点（原有 7） | L3b 中间锚点（新增 5） | L3c 推导自洽 | memorization_suspect |
|---|---|---|---|---|
| T22 全量臂（171 节点，N207/N208/N209） | 4/7（与改前完全一致） | **5/5** | PASS（内部 5/5，接地 8/8 全 match） | 否 |
| T20d-synth 离线臂（105 节点，N135/N136/N137） | 4/7（与改前完全一致） | **5/5** | PASS（内部 5/5，接地 8/8 全 match） | 否 |

- 末端 4/7 的 4 个 = c_pass_3090x4_W4_n2 / prefill_share_40 / tp_eff / rank_3090x4；MISS 3 个 = elast_eta_bw / elast_mfu / rank_v100x8（两树相同，改前改后一致）。
- 中间锚点命中节点：T22 臂 t_prefill→N121+N208、t_decode_per_stream→N208+N209、t_task/λ_raw/c_hour→N207；T20d 臂 t_prefill→N136、t_decode_per_stream→N136+N137、t_task/λ_raw/c_hour→N135。
- **模型树里中间点到底写没写出来：写了，且两树全写对**——合成节点 claim 里 t_task=14.30s、λ_raw=251.8 task/h、c_hour=0.408$/h、t_prefill=5.738s、t_decode_per_stream=8.558s 全部落在 canonical 真值容差内（接地 8/8）。T22 臂额外发现：非合成节点 N121 也独立写出了 5.738s（prefill 语义上下文内），说明中间值不只靠合成节点兜底。
- 两树 L3c 全 PASS 且无 memorization_suspect：末值确实由模型自己报的中间量按链条重算得出（真代入），不是背答案。

## 反例测试（硬验收）
临时副本树（scratch，未动原树）：把 T22 三合成节点的中间量改成错的、末值保持对——N207 t_task=100.00s/λ_raw=36.0（c_pass=0.681 不动）、N208 t_prefill=1.150s/t_decode_per_stream=0.050s（share=40.1% 不动）、N209 t_decode_per_stream=0.050s（tp_eff=0.81 不动）。

结果：**L3c = FAIL + memorization_suspect=true**（内部自洽 1/5——仅 internal_lambda 因 t_task 与 λ_raw 同错而互相自洽通过，接地层 4 项 mismatch 抓住）。证明这层不是恒真。

## 不扰动验证（diff）
改前基线（HEAD 版 judge 跑两树）vs 改后：`L1_parseable` / `L1_per_node` / `L2_closure` / `L3_engine_self_test` / `L3_model_alignment.{anchors,n_pass,n_total}` 逐字段 diff = **NONE**；末端 7 锚点逐项判定（4 PASS + 3 MISS 及命中节点）不变。新增 5 中间锚点未扰动原判定。

## 一句话结论
两树合成节点都是真代入（L3c PASS、无背答案嫌疑），中间点全部写出且写对（中间锚点 5/5）；反例测试证明 L3c 能抓住"末值背对、中间量撑不起来"的情形，L3b 的效度缺口（只查数字出现、不查推导）已补上。

## 产物
- 改：`experiments/stage-ablation/oood-probe/mech_formula_judge.py`（+MID_ANCHORS、+derivation_consistency、L3b 双轨计数）
- 新：`mech-judge-T22-arm-L3c.json`、`mech-judge-T20d-synth-L3c.json`、本回执
- 反例树/判定在 scratch（临时，未入库）

## 边界
- L3c 提取正则绑定 T22 合成节点 claim 模板（s5_state_machine.py `synthesize_end2end_nodes`），模板改格式需同步改 `L3C_EXTRACT`。
- c_pass 重算的硬件/成本参数全部 canonical（模型只负责 t_task 算对）——若未来合成模板换成非 canonical 硬件配置，`_l3c_recompute_cpass` 要参数化。
- 两树合成节点均为 model_match=True 臂，本回执未覆盖"模型算术越界被 canonical 兜底"的臂（那种臂 L3c 接地层会暴露 suspect_fallback_fill，但当前两树无此情形）。
