# origin: ai · 2026-12-08 · 五段注册（结论每条带文件指针 + 置信度）
# report — t8-cluster

## T8-audit（Part A 真实性审计，done）

1. **pfb 仓历史核验工件的核验真实性 M8=0.93（T6 r1 机械键盘域）**：三测协议下绝大多数「矛盾/质疑」条目通过，少量表演型条目被识别并计 0。
   指针：`experiments/T8-audit/intermediate-rounds-audit.md`（conf 0.6，Lead 本地单执行，无独立复核）。
2. **decomp-bench ablation-L1 review 记录 M8≈0.94**（分卷 B）；含 F2 复算（C2 数据勘误+正式检验）。
   指针：`experiments/T8-audit/decomp-bench-volume-B.md`（conf 0.6，同上）。
3. **T7.1 会议室域 M8=1.00 形式真实性满分**（分卷 C，X1-X13/A1-A14/U1-U18 三测 + 成本模型 exit 0 复跑）；同时暴露流程缺陷 N1（03-actions.md 单文件服务两域，工件不可按域追溯）。
   指针：`experiments/T8-audit/t71-meeting-volume-C.md` + `experiments/T8-matrix/runs/tselect-vfull-filecollab/m8-scorecard.md`（T8r1 第三域 M8=1.00）（conf 0.6，自复核 conf-0.2 降档）。
4. **审计发现的真流程缺陷（非表演）**：结构异常 N1（域后缀缺失）、W9 文件复用冲突——审计协议本身产生了可操作的流程修复项。
   指针：`experiments/T8-audit/intermediate-rounds-audit.md` §逐条审计（conf 0.7）。

## T8-lit（Part B 文献调研，done）

5. **阶段效应不均且非加性（P-B 获文献支持）**：PIVOT 阶段消融（Verify 13.3/Plan 11.4/Evolve 10.8/Inspect 4.2 平均下降）+ Reflexion 表 3（去测试 16pp vs 去反思 8pp，效应依赖另一阶段存在）⇒ 不能给每个 prompt 独立分配固定份额。
   指针：`experiments/T8-lit/lit-survey-pipeline-prompts.md` Q1（conf 0.9，7 源，但任务/指标/干预不同，数值不可移植）。
6. **critic/reviewer 有效性边界 = 可定位+可执行+可检验错误的反馈**；无外部反馈的自我修正在推理任务上不改善甚至降级（Huang et al. + Reflexion 无测试条件 0.52<0.60 两独立源）。
   指针：同上 Q2（conf 0.9）。
7. **评审偏差可伪造收益**（位置/冗长/自偏好，Zheng 2023 + Wataoka 2024）⇒ 换序/盲评/独立事实核验校准是必要的，不同模型评审不自动无偏。
   指针：同上 Q2 末段（conf 0.9）。
8. **直接证据缺口（如实登记）**：未找到「AutoGen/CrewAI/LangGraph 全阶段逐个仅清空 system prompt」的系统实验，也无 pfb 七段的直接文献证据 ⇒ pfb 矩阵实验的 novelty 在实验本身。
   指针：同上 Q1 末段（conf 0.85，仅限本次检索）。

## T8-matrix（Part C 矩阵 + c3-v3 组件析因，c3-v3 已收口 r277）

9. **freeze 效应是任务类型依赖的（最稳健发现 F1）**：开放选型域删 freeze 反而略高（Δ=-0.35），规格密集域删 freeze 显著降质（Δ=+0.779）⇒ freeze 不是 rubric 全局属性。
   指针：`experiments/T8-matrix/runs/c3-v3/reports/T8-C3v3-final-conclusion-r277.md` §F1（conf 0.5：同源 judge 全报告 conf-0.1 降档 + R4/R6 跨口径方向不一致的弱声明）。
10. **长度混淆排除成立（F2）**：B-none 地板 0.0（4/4 fail）vs sham 等长中性填充 0.875≈A-full 0.929 ⇒ 评分差异来自组件功能性内容而非 token 长度。
    指针：同上 §F2（conf 0.5，同上降档）。
11. **cover 与 truth 是独立维度（F3）**：B-none cover=1.0 但 truth=0.125（自发覆盖全部核验点但主张质量全灭）⇒ 联合判读设计成立。
    指针：同上 §F3（conf 0.5）。
12. **fullloop 完整链路：消融信号 < 测量噪声（F4）**：r265 pilot G2 区分力 1/12 PASS ⇒ 决策不投 54-cell 全量；r268 同源重放 κ=0.441、S02 长工件判分崩塌（0/45）⇒ 瓶颈在同源 judge 噪声而非链路深度。
    指针：同上 §F4 + `experiments/T8-matrix/runs/c3-v3/receipt-r264-fullloop-pilot.json`（conf 0.6）。
13. **双判官分歧来源 = J2 宽松版系统性偏松，非 J1 过严（F5，仲裁闭合）**：fresh-context J1 重判 6/6 复现 0 分 + 机械核对无误判。
    指针：同上 §F5 + `experiments/T8-matrix/runs/c3-v3/receipt-r6-*.json`（conf 0.6）。

## fullloop-judge-payload（T38 异族判分，pending）

14. **本地同族 27B judge 对 26 份 S04 终稿全部打 10/10（自偏好实证，无区分度）**；keyword coverage 66-80% 粗判无显著差异 ⇒ 异族 frontier judge 盲判（payload 已备妥）是 publication-grade 评分的必要步骤。
    指针：`modules/A-eval-infra/mechanical-judgment/data/cards/TASK-A21-t38-fullloop-hetero-judge.md` §背景 + `experiments/fullloop-judge-payload/fullloop-s04-payload.txt`（conf 0.8，任务书一手记录）。
15. **异族判分结果未落盘**（TASK-A21 交付物 `experiments/fullloop-judge/` 在本仓不存在；c3-v3 本地同源 fullloop 判分 judge-results-fullloop.json 显示 26 cell 全 10/10，与自偏好结论互证）。
    指针：`experiments/T8-matrix/runs/c3-v3/runs-fullloop/judge-results-fullloop.json`（2026-12-08 直接读数，conf 0.9）+ 全仓 grep 无 `experiments/fullloop-judge/` 目录（conf 0.8，结果可能在 arena 分支未 merge）。

## 缺口

- Part D（V-arena-native 对比）未开跑（TASK-B04 卡标 pending）。
- C3 paired runs（V-noralph 等变体）受顺序门禁约束（top-k 嫌疑段由 C2 定出后才开），c3-v3 收口时 C2 已算（receipt-r7-c2-behavior-proxy.json），paired runs 未落盘 ⇒ 变体级消融未完成。
- 异族 judge 重评（T38）未闭环（结论 15）。
- 全部 c3-v3 结论受同源 judge 效度威胁（conf-0.1 降档），publication 前需异族复评。
