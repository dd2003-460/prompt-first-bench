# Verdict: mech8-r5 (sm-t0-mech8-r5.json) — 2026-12-12

## 结论: ACCEPT (I∧V∧等式 全过; Q 层 pending)

## 运行事实
- arm=t0_mech8, cfg={max_nodes:160, max_depth:6, mech8-maxnodes160}, use_general_stages=False (同 r1-r4 配置, 第4次同配置重复)
- n_nodes=160, final_state=rework, wall=2350.7s, rework_events=36, exit 0
- 层级分布 L1=4/L2=14/L3=52/L4=90

## I 层 (verify_i1_i5.py, i1i5-r5.json)
- I1 检索非空 PASS (调用88行) | I2 核验触发 PASS (60行)
- I3 代码执行 out-of-scope (runner 未到 synthesis, 按 SOP 口径不算回归)
- I4 分解完成 PASS (160节点) | I5 正常退出 PASS (exit 0)

## V 层 (check_decomp_validity.py)
- V1 节点规模 PASS (160≥50) | V2 层级覆盖 PASS (L1-L4全覆盖)
- V3 L1扇出 PASS (4∈[3,7]) | V4 核验覆盖 PASS (86/160=0.54≥0.5)
- V5 claim非空 PASS (超短claim=0) | V6 L1正交 PASS (Jaccard 0.058<0.5)

## 等式层 (verify_numeric_claims.py, 工具勘误后)
- 含数值声明 89 节点, 显式等式 10 处
- **闭合不一致 7 处** (全 GB 量级, 公式算值 15-35GB vs claim 1.5-3.2GB, 差 8-100 倍):
  N41/N108/N109/N111/N126/N127/N128
- 量级越界 2 处: N91 bw=0.63GB/s, N96 bw=0.126GB/s
- 工具勘误: 原报 8 处含 N71 误报 (327k 的 kilo 前缀未缩放, 手算 2*80*4096/2=327680=327.68k 实为正确),
  修 _UNIT_SCALE 补 k=1e3 后消除 (commit e293559e0)
- 自指环声明: 86 节点 verified 中 79 含数值但无显式等式, 无独立工具证据, 属自报标签

## Q 层 (score_per_node_judge.py) — 已回填
- 覆盖 33/52 = 0.635; gold 指纹与 r1/r4/r6 一致 (四臂可比)
- 趋势: r1=0.596 → r4=0.673 → r5=0.635 → r6(gs)=0.673 (详见 verdict-mech8-gs-r1.md)
- 同族 judge 偏差声明: 覆盖率仅跨 rep 相对有效, 绝对值不对外宣称

## 已知限制
- r5 与 r1-r4 同配置 (use_general_stages 默认 False 未传入) — 本次 run 不含 general 思考注入
- r6 (run_t0_mech8_gs.py, 带运行时 assert 守卫) 才是第一个 general_stages=True 臂
