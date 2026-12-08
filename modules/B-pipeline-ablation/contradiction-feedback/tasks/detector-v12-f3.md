# TASK: 检测器 v1.2 因子级唯一性求解器（F3）

【执行前必读】
1. 本任务必须走 1-loop：先读 sop/arena-loop-pipeline.md + loop/prompt-first/00..04.5
2. 每阶段产出落盘 loop-artifacts/stages/<N>/
3. 完成后 commit + push
4. 通道故障 → 报告 Lead 降级，不得静默跳过

## 背景（自包含）

矛盾检测器 v1.1 对宏观量只做"闭合检验"（两条路径算同一量，对上判 clean）。盲区：底层因子错配但乘积守恒时全盲（V100 实证：题卡 3072bit×2.34 vs 真值 4096bit×1.752，带宽差 0.17% 判 clean，因子错 25%/34%）。
修法（D 定案）：加独立核验方程到满秩（对数域秩判据），解空间唯一化；矛盾以"多解"暴露。F1 已盘点（改前 d=1），F2 已设计（+E4/E5 后 d=0，锚点 TPUP c2957 + nvidia.cn PB-08744 双源，Wikipedia 废锚已剔除）。

## 任务

**改 `projects/decomp/bench/scripts/contradiction-detector-cold.py`（v1.1→v1.2，331 行）：**
1. 新增检查类 **class 3: factor_anchor_mismatch**（接口契约见 F2 文档 §5）：对每个有锚点的因子，|承诺值−锚值|/锚值 > factor_rel_tol → fire。锚点表内置（W=4096 bit, P=1.752 Gbit/s，容差 ≥0.5% 吸收 876/877 舍入口径）
2. 新增**求解器**：因子-方程矩阵（对数域）→ 解唯一性三态：唯一解=clean / 无解=contradiction / 多解(d>0)=indeterminate 扩展（exit 2，输出自由方向向量=哪些因子仍自由）
3. 零 gold 泄漏：反馈只说"你的位宽承诺与核验不符"，不泄锚值本身（沿用 task-card L91 句式约束）
4. 回归：① v1.1 的 11-case 回归（fixture 与对照方式见 `projects/decomp/bench/scripts/regression-thirdstate-20261208.md`）零翻转 ② V100 合成值 case（承诺 3072/2.34）必须 clean→contradicting ③ 真 spec case（4096/1.752）保持 clean

**⚠️ fixture 污染警告（12-08 事故）**：CLI 第 2 位置参数是 receipt 槽位，会把传入文件覆盖成回执。question-values 一律走 `--question-values` flag，绝不作为位置参数传。

## 产出

- decomp 仓：检测器 v1.2 + `regression-factorlevel-20261208.md`（13 case：11 旧 + V100 合成 + 真 spec，逐 case 对照表）
- pfb 仓：回归记录副本 `modules/B-pipeline-ablation/contradiction-feedback/research/regression-factorlevel-20261208.md`
- 两仓分别 commit + push（decomp 只 add 检测器+回归文档）

## 验收（Lead 独立复跑）

1. 11-case 旧回归零翻转（Lead 亲自重跑）
2. V100 合成值 case：exit 1 + factor_anchor_mismatch fire
3. 真 spec case：exit 0 clean
4. 多解暴露：构造删锚 case（只有 E1），exit 2 + 输出自由方向
5. 检测器行数 ≤450（超了拆模块，接口签名不变）

## 失败降级

- 求解器对现有 fixture 引入意外翻转 → 逐 case 定位，翻转不合理就回滚该 case 的改动并记录，不硬凑
- 行数超 450 → 拆 factor_solver.py 子模块（bridge 函数交换，签名即契约）
- 输出超限 → 分节增量写盘（先 11-case 回归落盘 commit，再加 V100 case），truncated 先核磁盘
