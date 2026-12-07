# origin: ai
# D-decomp-state-machine · 无归属/疑似归属文件登记（2026-12-08 补写）
# 格式：文件路径 | 一句话 | 疑似归属。登记代替搬迁；脚本引用多为硬编码，移动前须核。

## 疑似归属 sm-bench 单元（状态机核心+s5 benchmark+论文线）
- `research/sm-error-paths.md` | SM 错误路径（每种失败模式+触发条件+处理） | sm-bench
- `research/sm-leak-sop.md` | SM 防泄漏 SOP | sm-bench
- `research/sm-modification-log.md` | SM 修改日志（改目标函数/状态转移的原因+前后对比） | sm-bench
- `research/sm-thinking-sop.md` | SM 思考 SOP（设计决策推理过程） | sm-bench
- `research/s5-code-review.md` 与 `reports/s5-code-review.md` | S5 状态机代码审查（两份同名，疑似重复/一份为拷贝） | sm-bench
- `research/r14-calibration-analysis.md` | r14 校准分析（数据源 runs-s5-sm-gpu.json） | sm-bench
- `research/r14-tree-quality-audit.md` | r14 树质量人工审计 | sm-bench
- `reports/ftm-bench-report.md` | S5 SM F/T/M 三臂对比（gpu 题） | sm-bench
- `reports/farm-163-profile-20261115.md` | F-arm 163-node 臂画像 | sm-bench
- `reports/nat-mc-v3-r2-profile-20261115.md` | nat-mc-v3 r2 画像 | sm-bench
- `reports/T23-semihetero-analysis.md` + `research/T23-gold-gap-diagnosis.md` | T23 semi-hetero judge(Qwen2.5-7B) 分析 + gold 差距诊断 | sm-bench
- `reports/T25-research-hook-v2-validation.md` + `research/T25-research-hook-v2-validation.md` + `research/research-hook-sop.md` | research_hook v2/v3 通道验证与 SOP（同名两份） | sm-bench
- `research/t53-milestones.md` | T53 状态机里程碑时间线 | sm-bench
- `research/t53b-test-plan.md` | T53b 批量验证测试规划 | sm-bench
- `research/roofline-precedent-check-20261204.md` | Roofline 先例交叉验证 | sm-bench
- `research/longterm-vision-survey.md` | T53 长期方向调研（目标函数驱动自适应推理） | sm-bench
- `research/pfb-complete-history-20261126.md` | PFB 完整探索历史脉络（前 S 版本+T1-T8） | sm-bench
- `research/exploration-history.md` | PFB 探索路径全景（编号整理版 v2） | sm-bench
- `reports/DESIGN.md` / `reports/PIPELINE.md` / `reports/README.md` | stage-ablation 消融实验设计/管线/说明 | sm-bench
- `reports/paper-draft.md` / `reports/phase4-paper-draft-20261119.md` | 论文草稿两版（stage-ablation / S5 消融） | sm-bench
- `research/novelty-placement.md` | phase4-paper 论文 claim 结构的 novelty 落位决策 | sm-bench
- `reports/hardware-survey-qwen-deploy.md` | Qwen 部署性价比硬件调研（2026-11-03） | sm-bench（外围，硬件线）

## 疑似归属 q-battery-gold-match 单元（Q probe 线）
- `research/gpu-hardware-candidates-20261124.md` | GPU 硬件候选集（#53 V_fine 判断输入 / #10 瓶颈判断模块） | q-battery-gold-match 或 10-decomposition（两头引用，暂挂 q-battery）

## 疑似归属 10-decomposition 单元
- `research/idea1-collision-20261122.md` | Idea 1 撞车调研（瓶颈理论+树结构+深节点信息收益） | 10-decomposition
- `research/dreamcoder-lilo-stitch-collision-20261123.md` | DreamCoder/LILO/STITCH 撞车调研+应用映射 | 10-decomposition
- `reports/novelty-scan-2026-11-07.md` | 新颖性撞车扫描（⚠️ research/ 下同名文件已不存在，仅此一份） | 10-decomposition

## 疑似归属 T53-bus 单元
- `data/tasks-legacy/cards/T-*.md`（T-nat-synth-verify / T-soc-arena / T-soc-ckpt-team / T-soc-pending77-team / T-soc-upperbound-thinking 等 2026-11-16 卡片） | T53 时代的任务卡遗留 | T53-bus

## 无明确归属（历史/杂项）
- `research/2026-11-07-idea-list.md`（origin: human，D 口述 idea 清单） | 原始意图档案，不归任何单元 | 无归属（保留原位）
- `research/2026-11-07-thought-stamp-belief-editing.md` | 思想钢印/信念可编辑性调研 | 无归属（早期 idea 调研）
- `research/2026-11-11-idea-research.md` | 原始 idea 滚雪球调研 | 无归属（早期 idea 调研）
- `research/TODO-ego-direct.md` | ego-direct 一次修好 TODO（2026-11-18） | 无归属（运维 TODO）
- `goal-lg-infra-complete-{decomp,design,verify}-20261203.md`（module 根下三份） | lg-infra-complete goal 的 stage-gate 各阶段产出 | 疑似 lg-pilot-p2+p3 联合（goal 横跨两单元），暂挂无归属
