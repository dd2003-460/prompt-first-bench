# Design · pfb-gold-completion（02 改动设计）

> origin: ai · 2026-12-06 · 最小改动 + 可回滚。decomposition 见 tasks/decomposition-gold-completion.md。

## 改动项表

| # | 目标文件 | 改动描述 | 回滚方式 | 验证方法（前后对照） | 正交性 |
|---|----------|----------|----------|----------------------|--------|
| K1 | `experiments/stage-ablation/gpu-catalog/schema.json`（新建） | 目录字段 schema：model/vendor/generation/architecture/vram_gb/vram_bw_tbps/tdp_w/price_usd/int8_tops/fp8_tops/nvfp4_tops/release_year/source_url/source_ts；每卡一记录，代际分组 | 删除文件（git rm） | schema 能被 jsonschema 校验；空文件+1 条样例记录过校验 | 独立数据定义，不动任何现有文件 |
| K2 | `gpu-catalog/catalog.json`（新建） | 按 §2 全集填 14 卡数据（NVIDIA 8 + AMD 2 + Apple 4），每值带 source_url+ts；缺值标 null+[待核验] | 删除文件 | completeness 检查脚本输出 100% 字段覆盖且 [待核验]≤20% | 只写数据不写逻辑 |
| K3 | `gpu-catalog/check-completeness.py`（新建） | 机械检查：卡数×字段数非空率、代际整齐度（每厂商×代际组≥2 卡或标"单卡代际"+理由）、[待核验]占比 | 删除文件 | 对 K2 输出 PASS/FAIL 行；对故意删字段的负例输出 FAIL | 只读 catalog.json |
| K4 | `experiments/stage-ablation/sensitivity-analysis.py` | 头部 POWER/MEM_GPU/FP8_MULT 三个硬编码 dict 改为读 catalog.json（映射 5 卡键名）；**公式主体零改动** | git revert 单 commit | 改前基线=sensitivity-results.json 现值（winner 3090×4 NVFP4 $0.256）；改后用 catalog 中 5 卡值重跑，若 catalog 值==旧硬编码值则矩阵逐格相等（一致性回归） | 只动数据源层，K1-K3 的前置产物 |
| K5 | `gpu-catalog/alignment-report.md`（新建） | 5 卡×8 关键字段：catalog 值 vs p1-param-v4-round1 变量表/旧硬编码 逐值比对，差异逐条标原因（谁对+来源） | 删除文件 | 一致率 100%（每格有结论）；差异格有来源引用 | 只读 K2+变量表 |
| K6 | `tasks/T-GPU-CATALOG-XCHECK.md`（新建） | B2 arena 交叉检验任务书：候选全集完备性+排除理由（输入=decomp §2） | 删除文件 | 任务书过 arena-outsource 门禁（台账/分支/回执指纹） | 独立任务卡 |
| K7 | `experiments/stage-ablation/gold/S5.md` | v2 更新：①arena 四问裁决结果逐条落（✅/修正）②bonus 20 变量回写扩展节（机械检查过的）③每节加校验状态列 ④版本号+日期 | git revert 单 commit | 改前=gold v1（conf 0.5）；改后：四问 4/4 或有修正记录；扩展节每项带来源；commit 落 | 依赖 arena 回执（A1），与 K1-K6 无文件交集 |

**正交性自检**：K1-K3 只建 gpu-catalog/ 新目录；K4 只动 sensitivity-analysis.py 数据源层；K5/K6 只建新文件；K7 只动 gold/S5.md。任意两项文件集不相交 ✅。K4 依赖 K2（时序），K7 依赖 arena 回执（时序），其余无依赖可并行。

## 验证矩阵

| 验证 | 输入 | 期望 | 对应验收项 |
|------|------|------|-----------|
| V1 schema 校验 | K1+K2 样例 | jsonschema PASS | B 完整度前置 |
| V2 completeness | K3 跑 K2 | 100% 覆盖，[待核验]≤20% | §8 B 项 |
| V3 一致性回归 | K4 重跑（catalog 值==旧值时） | 矩阵逐格==现 sensitivity-results.json | C winner 稳定性 |
| V4 对齐一致率 | K5 | 5×8=40 格全有结论 | §8 B 项 |
| V5 arena 回执 | K6 派发 | 回执 JSON 落盘+差异项有解释 | §8 B2 项 |
| V6 gold v2 | K7 | 四问裁决逐条带引用+扩展节带来源 | §8 A 项 |

## 派发计划（03 用）

| 任务 | 载体 | 依赖 |
|------|------|------|
| K1+K2+K3（schema+采集+检查） | sub-27b（数据检索+落盘，任务书含 schema+候选全集+来源要求） | 无 |
| K6（arena 任务书）→ 派发 | Lead 写卡 + sub 走 ego-browser 提交 | 无（与上并行） |
| K4+K5 | sub-27b（改数据源+比对报告） | K2 完成 |
| K7 | Lead 裁决 + sub 落盘 | arena 公式核验回执（在跑） |

## 风险与降级

- 市场价格源波动 → K2 价格字段带 ts，K5 差异格允许"价格时效差"结论（不算未解释差异）。
- arena 不可用 → K6 降级本地 conf-0.2，B2 标"未经环外检验"。
- K4 重跑 winner 翻转 → 不视为失败，走 decomp §5 回退表归因（值错→K5 修值；公式错→K7 修 gold）。
