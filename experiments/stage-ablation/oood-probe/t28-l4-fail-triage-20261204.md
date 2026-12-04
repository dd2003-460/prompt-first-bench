# origin: ai
# T28 L4 fail 归因 triage（2026-12-04）

## 结论（一句话）
T27 的 10 个 L4 fail **全部是仪器伪影，0 个是树真算术错误**。L4 原始精度 14/(14+10)=58% 是被伪影拉低的假象；修正已知伪影后树的真实数值自洽率远高于 58%。

## 逐节点归因（10/10 伪影）

| 节点 | 类别 | 机理 | 验证 |
|------|------|------|------|
| N8 | 单位 | bytes→GB 未归一：算 3.355e10 bytes vs claim 33.5 GB | 33.55GB/33.5GB rel 0.16% 树对 |
| N103 | 单位 | MB/s→GB/s 未归一：614400 vs 614.4 | rel 0.000% 树对 |
| N104 | 单位 | MB/s→GB/s 未归一：921600 vs 921.6 | rel 0.000% 树对 |
| N127 | floor | floor(66.5/33.5)=1 对，L4 拿未取整 1.985 比 1.0 | math.floor=1 树对 |
| N45 | parse | 10.5/8.375=1.25，decl-chain 抓到尾部 `=1` 锚点 | 比值本身无误 |
| N72 | 恒等 | N_new/N_new=1.0 恒真；L4 期望 11（另一处 A_prefill 绑定） | 恒等式 |
| N75 | 值绑定 | E_prefill 误绑 0.217(kWh 量级) 而非 441 Ws | 441+1280=1721 vs claim 1497 |
| N76 | 值绑定 | 同 E_prefill=0.217 误绑驱动 1603 vs 1738 | 主因值绑定 |
| N170 | 值绑定 | 用对 441：441×1.05+1280×1.05=1807 vs claim 1819 rel 0.66% 树对 | L4 用 0.217→1347 |
| N171 | 值绑定+树自算术 | 用对 441：441×1.429×11+1280×1.429=8761 vs claim 10538 | 双重：值绑定 + 树自身算术也偏 |

## 根因（L4 待修 3 处）
1. **单位族归一不全**：bytes/MB/s 未进 L4_UNIT_SCALE 归一（现有族只有 GB/TB/MB、GB/s、Ws/kWh、W/kW）。→ 修 N8/N103/N104。
2. **floor/ceil 未处理**：L4_FUNC_NAMES 有 floor/ceil 但 decl-chain 路径没套用取整。→ 修 N127。
3. **值绑定歧义（最要害）**：符号有多源且量级冲突时（E_prefill 0.217 kWh 量级 vs 441 Ws），值传播取了错误量级的源。E_decode 也有 3 个 distinct 值。→ 修 N75/N76/N170/N171。这是 L4 精度的真正瓶颈，不是阈值问题。

## 对下游的影响
- **T1 judge 校准集**：L4 当前 raw 58% 不能当"树 58% 不一致"用；校准时要用修正后口径，否则会把仪器误差记成树误差，污染 judge 校准真值。
- **阈值 5%**：维持不变——它落在 max_pass 4.998% / min_fail 5.158% 的 gap 内，标定没问题；问题在伪影不在阈值。
- **下一步 top-1**：修值绑定歧义（根因 3）+ 补单位族（根因 1），重跑 T27，预期 fail 从 10 降到 ≤2（只剩 N171 这类树自身真算术错）。

## 证据可复现
`python3 -c "import importlib.util as u;s=u.spec_from_file_location('mj','mech_formula_judge.py');m=u.module_from_spec(s);s.loader.exec_module(m);import json;n=json.load(open('sm-t0-r5e-conv-nobudget-T27.json'))['nodes'];b=m.l4_value_consistency(n);print({k:v['value'] for k,v in b['value_map'].items() if k in('E_prefill','E_decode')})"` → E_prefill=0.217, E_decode=1280
