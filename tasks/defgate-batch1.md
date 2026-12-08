# defgate-mechanization · 任务卡（03-dispatch）

【执行前必读】
1. 本任务必须走 1-loop：先读 sop/arena-loop-pipeline.md + loop/prompt-first/00..04.5
2. 每阶段产出落盘 loop-artifacts/stages/<N>/
3. 完成后 commit + push
4. 通道故障 → 报告 Lead 降级，不得静默跳过

## 范围（本卡=批次 1，K1-K2+K8；K3/K4-K7 批次 2 另卡）

**K1 计数器**（owner: sub-27b，载体: pfb 仓）
- 写 `pfb/bench/defgate/decomp-gate-counter.py`（≤150 行）：输入分解树 JSON（节点含 name/definition/children），输出三计数+断点数
- 判据（机械，无 LLM）：叶子节点 definition 为空=缺定义；definition 含节点自身名=自指；definition 不含"测量/实测/查表/knowledgebase 字段引用"=断锚点
- 树 JSON 格式：若 V2 探针树（knowledgebase/hardware/research/posterior-derivation-probe-20261208.md）是 md，先转 JSON（转换脚本同目录，转换规则写进脚本 docstring）

**K2 负对照**（owner: sub-27b，依赖 K1）
- `pfb/bench/defgate/tests/`：扰动树×3（删 definition/改自指/断锚点）+ 对照树×1（未扰动）
- 跑 counter 出回执 JSON：扰动 3/3 被抓 + 对照 0 误报 = pass；回执含逐节点判定明细

**K8 熔断器**（owner: Lead，与 K1/K2 并行）
- decomposition.md 追加"熔断日志"节：规则（同轴修≥2 轮且验收指标未移动→冻结→arena+环外强 AI 审方向→裁决落盘才解冻）+ 演练记录（模拟触发一次，动作清单可执行）

## 验收（批次 1）
- counter --selftest 退出码 0；回执 JSON 存在且扰动 3/3
- 熔断日志节落盘+演练记录存在
- commit hash 回报（pfb 仓，显式路径 add，禁 git add -A）

## 降级
- V2 树格式转换失败 → 用 T0 gold 树（pfb/bench/rubric-v3/tasks/T0-local-27b/）构造最小树替代，标注替代原因
- sub 撞输出上限 → 分小节增量落盘

## 地基复核记录（03 门禁）
- 引用结论：#66 三预测(②IDEA-INDEX)/V2 探针(②文件在档)/#65 秩检查(②已收口)——均为背景，不充当判据前提
- 存活缺口：V2 树是否 JSON [待核验]——若错=K1 加转换步（不废步）
- 粒度：K1 写<150 行 OK；K6（批次 2）大写入已标增量落盘
