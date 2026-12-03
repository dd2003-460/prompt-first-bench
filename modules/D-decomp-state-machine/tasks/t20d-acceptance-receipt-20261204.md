# T20d 验收回执 — 工作点层四规则（W/B/E/M）验收臂

# origin: ai
日期: 2026-12-04 · 载体: oood-probe/s1 副本 · 0 LLM 四探针 + LLM 验收跑 + goldcov judge

## 结论（一句话）
**验收 2/4 通过**：①非豁免 INST/W 非叶=0 ✅ ②深层 W/INST 占比 0.284<0.30 ✅ ③覆盖 0.5455 < OFF 臂 0.7955 ❌ ④重复槽位 15 > 5 ❌。
结构修对了（叶子性+深层占比达标），但**信息覆盖和去重不够**——修了比不修"更干净但更瘦"，不是"修了不比不修差"。

## 验收臂配置（任务书指定）
`use_contrib_predicate=False + use_inst_layer_sep=True + use_workpoint_rule=True + merge_workpoint_siblings=True`
（demote_formula_parents=False, wp_merge_jac_threshold=0.5）
同 212 节点那次配置：max_depth=4 / max_nodes=500 / stop_criterion=necessary / webllm 关。

## 树概况
- T20d 臂: **102 节点**（>60 防坍缩 ✅），1101s，max_depth=4 终止，state=rework
- 对照: baseline212=212 节点 / off199=199 节点（无修复发散臂）

## 四判据（③ 靶 = OFF 臂实测，Lead 2026-12-04 更新）
| 判据 | 靶 | T20d 实测 | 结果 |
|---|---|---|---|
| ① 非豁免 INST/W 节点非叶数 | =0 | **0**（violators=[]） | ✅ PASS |
| ② 深层(L3+) W/INST 占比 | <0.30 | **0.284**（23/81） | ✅ PASS |
| ③ 密度/覆盖 ≥ OFF 臂 | 密度≥0.1759 且 覆盖≥0.7955 | 密度 **0.2353**✅ / 覆盖 **0.5455**❌ | ❌ FAIL |
| ④ 重复槽位 ≤5 且树>60 | ≤5 且 >60 | 重复槽位 **15**（带子 8）/ 树 102✅ | ❌ FAIL |

**ALL_PASS = False**

## 对照基线（同尺，0 LLM 回放复现）
| 臂 | 节点 | ③密度 | ③覆盖 | ④重复槽位(带子) |
|---|---|---|---|---|
| baseline212 | 212 | 0.1462 | 0.7045 | 27 (22) |
| off199（无修复发散） | 199 | 0.1759 | 0.7955 | 18 (13) |
| **T20d（验收臂）** | 102 | 0.2353 | 0.5455 | 15 (8) |

注：④ 算法按 Lead 2026-12-04 正式定义（槽位版重复实例化检测）。取 Lead 点名 5 SKU
（H100/A100/M2 Ultra/RTX 4090/TPU）时 off199 带子=13 与 Lead 基线完全一致；
baseline212 复现 27(22) vs Lead 报 29(24)，方向一致（Lead 的 "..." 可能含额外 SKU）。

## ④ 失败根因（诊断）
M 规则归并**确实生效**（日志 1 次归并：parent N9 的 {N33,N34,N35}→N40 表节点，mean_jac=0.723），
但 15 个重复槽位仍远超靶 5。主因：
- **N32**（L3，"满足 20 tok/s 硬约束的最小理论显存带宽…"）同时命中 7 个槽位
  （bw/mem/thru × H100/A100/RTX4090），是"跨 SKU 汇总带宽/显存"节点，被重复实例化检测反复计入。
- 深层仍有大量 per-SKU 计算节点（N59/N61/N68/N118/N119/N120/N133…）各带 2-3 子，
  未被 M 归并（quant-tier/Jaccard 未达 0.5，或非同父兄弟）。
- **本质**：W 规则把 SKU 工作点判成叶子（①②达标），但这些叶子节点本身仍是"公式+SKU 求值"
  → 被 ④ 的槽位检测抓成重复实例化。M 只归并"同父 per-SKU 兄弟"，跨父/跨层的重复没覆盖。

## ③ 失败根因
T20d 树 102 节点（比 off199 瘦 97 节点），judge 命中 24/44。丢失的主要是 gold 的细粒度
带宽/访存机制因子（eta_bw、gather stride、L2 cache、cuBLAS 路由、MFU、regime 切换等，
judge 判 ✗ 集中在 N-3.2.x 分支）。off199 发散臂靠多节点把这些因子铺开命中 35/44。
→ **叶子化/归并把"冗余"连同"必要的细粒度因子"一起压掉了**，覆盖下降。

## 交付物
- `s1/s5_state_machine.py`: 四规则 238 行 + 本轮 2 处修复（M 归并 quant-tier 分组 bug + W 计算痕迹正则补 $/%）
- `run_t20d_acceptance.py`: 验收臂 runner
- `t20d_metrics.py`: 四判据 0 LLM 指标提取
- `sm-t0-r5e-conv-nobudget-T20d.json`（树）+ `-goldcov.json`（judge）+ `t20d-on.log` + `-judge.log`
- `t20d-metrics.json`: 四判据指标回执（机器可读）
- `t20c_probes.py`: 0 LLM 四探针（全 PASS）

## 0 LLM 四探针（设计 §4，验收前已跑）
probe1 W 命中 ✅ / probe2 豁免收窄 ✅ / probe3 归并探针 ✅ / probe4 默认关字节级一致 ✅ → ALL PASS

## 下一步建议（供 Lead 裁决）
①②已达标证明"叶子化方向对"；③④失败指向**归并/叶子化过度**——需要：
(a) M 归并扩展到跨父/跨层同轴工作点（不止同父兄弟），或 (b) W 叶子化保留"细粒度机制因子"
（只对"纯 per-SKU 求值"叶子化，对"含机制/公式推导"的节点放行）。二选一或组合，
否则"修了比不修差"（覆盖 0.5455 < 0.7955）不满足验收靶。
