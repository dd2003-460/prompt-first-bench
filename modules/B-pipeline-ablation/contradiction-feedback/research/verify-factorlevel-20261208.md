# verify.md — pfb-factor-level-uniqueness 前后对照验证（2026-12-08）

## 对照表（改前基线 = 检测器 v1.1 @ead020a；改后实测 = v1.2 @e6367dc，Lead 独立复跑）

| 验证项 | 改前（v1.1） | 改后（v1.2） | 结论 |
|---|---|---|---|
| V100 合成值 case（承诺 3072/2.34，`--device tesla-v100`） | rc0 **clean**（乘积守恒盲区：因子错 25%/34% 但带宽差 0.33%，双路径全闭合） | rc1 **contradiction**，factor_anchor_mismatch×2（W 偏差 25.000%、P 偏差 33.562%，tol 0.5%），factor_report rank=2 d=0 | ✅ 盲区封闭，合成值曝光 |
| V100 真 spec case（4096/1.752） | rc0 clean | rc0 **clean**（verdict=clean，contradictions=0，rank=2 d=0） | ✅ 零误报 |
| 删锚多解 case（`--device tesla-v100-e1-only`） | rc0 clean（无因子级检查） | rc2 **indeterminate**，classification=multi_solution，rank=1 d=1，free_directions=[[W,−1],[P,+1]] | ✅ 多解暴露（盲区几何显式输出） |
| 11 旧 case（无 --device） | 各自 verdict 基线 | **零翻转**（verdict/contradictions/indeterminates/suspects 四类签名逐 case 一致，stash 双跑机械比对 + Lead 独立复跑） | ✅ 向后兼容 |
| 回执零泄漏（锚值 4096/1.752/900 不入回执） | n/a | grep 三份回执全 0 | ✅ 零泄漏 |
| 因子-方程矩阵秩（V100 带宽） | 1 方程（乘积守恒），r=1，d=1 | 3 方程（+E4 位宽锚 +E5 引脚锚），r=2，d=0 | ✅ 满秩，真值唯一确定 |
| tolerance 稳健性 | n/a | 平台区 [1e-8, 1e-3]（秩判定不翻转） | ✅ 数值稳健 |
| 代码体量 | 331 行单文件 | 449 行 + factor_solver.py 288 行（拆模块，接口签名即契约） | ✅ ≤450 上限 |

## 结论

改动的价值 = 乘积守恒盲区从"判 clean"翻成"rc1 曝光因子错 25%/34%"，且真 spec 零误报、11 旧 case 零翻转、删锚场景正确暴露 d=1 自由方向。四项验收标准（decomposition.md）全部达标，全部数字 Lead 独立复跑（非 sub 自报）。

## 残留问题（诚实标注，不硬凑）

1. **[残留] 满秩=必要条件非充分**：满秩保证"需要几条方程"的下界，因子是离散规格值，故 F2 强制每因子另有独立一手锚点（双防线）。检测器只覆盖纯乘除链（对数域线性化），仿射/加减耦合结构走 SOP 人工兜底（SOP §4 已写明边界）。
2. **[残留] 锚点验证强度不均**：TPUP c2957 静态 HTML 仅 meta 标签含 4096/876（规格表 JS 渲染，静态抓取=弱验证）；nvidia.cn PB-08744 PDF 解压流含值但上下文未逐值确认。80 SM/5120 CUDA 因 Wikipedia 双源之一=废锚降为 [待核验]（knowledgebase f74785e 已标注）。
3. **[残留] 10 卡范围**：187 张题卡中 grep 命中 10 张，177 张未扫（结论带范围声明，fullrank-rescan-20261208.md）。#2 的 8533MT/s/256bit 未对 JEDEC/GB10 datasheet 重核（conf med）。
4. **[残留] 检测器 device registry 目前只有 tesla-v100 / tesla-v100-e1-only 两个 device**，推广到其他 GPU 需扩 DEVICE_REGISTRY（F4 只标注了嫌疑，未给其他卡建锚点）。
