# report · autoresearch-sm
# origin: ai · 2026-12-08 补写（结论摘自 design.md 任务表 + trial/c4/，未新增实验）

## 结果
路径 C（抽 ARIS 件接入现有流程）试跑完成，C1-C4 全 done（design.md 任务表）：
- **C3a/b 数字复算**：idea53 核心数字独立重写复算 ALL_MATCH（flip 0.4344–0.5627 /
  shift 0.1655–0.2307 / H(D|S) 0.7128–0.7667 / flat 对照精确=0 / 24 置换不变，
  4 平台 seed=42）。验收通道偏离任务书：原计划 arena 跨族 LLM，实际用 deterministic
  通道（纯闭式计算 claim，确定性核验更强；C3b-verdict.md 记录理由）。
- **C4 三病验收**（trial/c4/C4-THREE-DISEASES.md）：
  - 病① 陷入局部：7 轮 finding 记账，stale 峰值 0，pivot 未触发——计数器行为正确。
  - 病② 无常设批判：kill-argument 审查跑了（verdict 落盘）；抓到 1 个假 major
    （P_4 未引 ID3，实为材料范围太窄，Lead 修正）。
  - 病③ claim 失效不传播：试跑期间真实 run 状态未被碰（sha256 前后一致）。
- 状态机终态：两 phase accepted，run→COMPLETE。

## 置信度
- ⚠️ 单 run（idea53-repro），n=1；三病数字是"机制跑通了"的证据，不是"治好三个病"的证据。
- 病① 的"未触发 pivot"在无压力 run 上是平凡结果（每轮都有新发现本来就不该 pivot）。
- kill-argument 假 major 说明批判环节的材料圈定要人工把关，不是全自动可靠。

## 缺口
- B1（自建认知层 MVP）阻塞在"C 试完"，未启动；U1（直装 Claude Code 对照）等 D 确认订阅。
- 素材缺口：试跑后是否推广到第二个 run 无记录。
