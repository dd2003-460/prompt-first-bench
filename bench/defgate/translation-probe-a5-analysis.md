# A5 跨题稳定性探针分析（2 新域 × 2 模型，2026-12-09）

> origin: ai
> 配套 receipt: translation-probe-a5.json（机械 judge 原始输出，含每题每模型的
> status / spearman / top1 / rel_err / usage(token 成本) / meta / 解析出的公式 / 原始输出路径）
> 判分脚本: translation-probe-a5-judge.py（含 --selftest 自检：gold 复现 GT、辅助量展开等价、
> 违规符号名→NUMERIC_FAIL、spearman 健全性，全部 PASS）
> 对照数据: translation-probe-20261208.json（T0 r1: 27b+35b）、translation-probe-20261209-qwen4.json（T0 r2: 27b+qwen4）

## 一、题面设计（本探针新增 2 题）

| 题 | 域 | 目标函数 | 优化方向 | 候选 | GT 排序（sympy 实算） |
|----|----|---------|---------|------|----------------------|
| domain1 | OR 排产 | 周利润 = Σ qty_i·(unit_price_i − material_cost_i)，9 符号 | max | P1-P4 | [P1,P3,P4,P2]（18100/15500/18050/15950 元/周） |
| domain2 | 机房制冷成本 | 年成本 = min(load_ratio^(1+pexp),1)·need_cool/cop_rated·elec·hours + capex/payback，9 符号，含分段 | min | CH1-CH4 | [CH3,CH4,CH2,CH1]（569833/732053/946255/1256400 元/年） |

- 符号名在题面中以锁定表显式给出（仿 T0 的 CONST_TABLE 做法）——否则模型自由发明
  常量名，judge 的代入会把"命名混淆"误判为"公式错误"，失去对公式保真的判别力。
- domain2 的 GT 用 sympy 算出后与纯 python 手算交叉验证一致（assert 通过）；
  CH1 恰好落在 load_ratio=1.167≥1 的满载分支，天然覆盖了分段函数的另一支。
- judge 对题面显式定义的辅助量（need_cool_kw、load_ratio）做确定性机械展开
  （题面恒等式代入，非宽容猜测）；自造同义词缩写仍判 NUMERIC_FAIL（不宽容）。

## 二、机械 judge 结果（全部实跑数字，receipt 可查）

| 题 | 模型 | status | spearman | top1 | rel_err（每配置） | token 成本(prompt/comp/total) |
|----|------|--------|----------|------|------------------|-------------------------------|
| domain1 | 27b | OK | 1.0 | ✅ | P1-P4 全 0.0 | 579/96/675 |
| domain1 | 35b-A3B | OK | 1.0 | ✅ | P1-P4 全 0.0 | 590/127/717 |
| domain2 | 27b | OK | 1.0 | ✅ | CH1-CH4 全 0.0 | 756/178/934 |
| domain2 | 35b-A3B | OK | 1.0 | ✅ | CH1-CH4 全 0.0 | 767/218/985 |

- 4/4 全部一次通过（retry=0，无 MTP 空输出事件；thinking 关闭，max_tokens=16000 充足）。
- 两模型在 domain2 上都写出了正确的 **Piecewise 分段**（27b 用辅助量书写，35b 直接展开
  need_cool_kw），机械展开后与 gold 逐位相等 → rel_err 精确 0.0。
- domain1 是线性式，两模型输出与 gold 逐字符等价（只差空格）→ rel_err 精确 0.0。

## 三、跨题稳定性：A5 vs T0 r1/r2

| 题 | 模型 | spearman | rel_err（均值） | 备注 |
|----|------|----------|----------------|------|
| T0 r1 | 27b | 1.0 | 0.674 | 排序完美，数值系统性偏低 ~33% |
| T0 r1 | 35b-A3B | 1.0 | 0.885 | 排序完美，数值偏低 ~11% |
| T0 r2 | 27b | 1.0 | 0.718 | 排序完美，与 r1 偏差漂移 +0.044 |
| T0 r2 | qwen4(≈35b 系) | NUMERIC_FAIL | — | 符号名违规 pre_flops；宽容后 spearman=0.80（V100/3090 错位） |
| A5 domain1 | 27b | 1.0 | 0.0 | 精确复现 |
| A5 domain1 | 35b-A3B | 1.0 | 0.0 | 精确复现 |
| A5 domain2 | 27b | 1.0 | 0.0 | 精确复现（含分段） |
| A5 domain2 | 35b-A3B | 1.0 | 0.0 | 精确复现（含分段） |

注意口径：T0 的 rel_err 高是因为 gold 是多因子复合公式（摊销+电耗+故障 除以
吞吐×通过率×100），模型漏项/口径差会产生 ~30-90% 数值偏差但排序仍对；
A5 两题是题面逐字给出算式的"显式公式翻译"，gold 与题面同构，rel_err=0 是
"逐字复刻成功"的直接度量，与 T0 的 rel_err 不可直接比大小，但 spearman 同口径可比。

## 四、结论（分三档，带证据）

**1. 排序保真（spearman）：跨题成立 ✅**
- 证据：3 题 × 3 个模型-轮次（T0r1/27b、T0r1/35b、T0r2/27b、A5 四项）spearman 全 1.0，
  top1 全中；27b 在 3 个不同域（GPU TCO / OR 排产 / 制冷成本）排序零错位。
- 边界：n=4 候选的 spearman 分辨率有限（最小可分辨位移=0.2），"全 1.0"证明的是
  "无排序破坏"，不是"排序敏感度满分"。

**2. 数值保真（rel_err）：部分成立 ⚠️**
- A5 两题两模型 rel_err=0.0（精确）——对题面显式给出算式的题，翻译是逐字忠实的。
- T0 两模型 rel_err 0.67-0.89——对需要自行组装多因子结构的题，数值系统性偏离
  （27b 漏 tp_eff/KV 项，35b 口径差），但排序未被破坏。
- 即："公式骨架保真"成立，"隐式结构组装的数值精度"不成立。

**3. 符号名纪律（NUMERIC_FAIL 风险）：部分成立 ⚠️**
- A5 4/4 严格遵守锁定符号名（含正确使用辅助量）；T0 r2 的 qwen4 犯 pre_flops 违规
  → 机械判 NUMERIC_FAIL（宽容后 spearman 也降到 0.80）。
- 27b 三轮零违规；35B-A3B 本轮零违规但其同系模型在 T0 r2 有过违规先例——
  符号名纪律不是模型族的稳定属性，是 per-model 波动。

**跨题稳定性总结**：27b 的"排序保真"跨 3 域稳定成立（3/3 题 spearman=1.0）；
"数值精确"只在题面显式给出算式时成立；35B-A3B 本轮表现与 27b 持平（4/4 全对），
但其同系在 T0 r2 的 NUMERIC_FAIL 提示跨轮方差大于跨题方差——**单轮全绿不足以
宣称模型级稳定性，需要每题 ≥2 轮**（本探针受时间预算限制只跑了 r1，此为已知缺口）。

## 五、可复现
```bash
cd pfb/bench/defgate
python3 translation-probe-a5-judge.py --selftest   # judge 机制自检（离线，不调模型）
python3 translation-probe-a5-judge.py              # 全流程（需 27b@8787 + 35b@8000 在线）
```
