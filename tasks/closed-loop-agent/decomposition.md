# closed-loop-agent-system 分解（00-decomp · 2026-12-07）

# origin: ai

## 任务一句话

给 pfb 闭环研究 agent 系统补两个已确认真缺口：①缺口跨轮持久化 ②记忆写入裁决。架构=D 12-07 确认的单军师（persona-advisor 纠偏）+ 单执行线（cc ralph 串行，硬门禁在 lead 跑回执脚本）。

## 分解树

```
closed-loop-agent-system
├── A 缺口注册表（缺口①）
│   ├── A1 schema 设计（来源 run/节点/类型/状态/是否已 rework/lineage 字段定义）
│   │     原子: 执行=写 schema JSON + 1 条样例; 判据=schema 可被 python jsonschema 校验通过
│   ├── A2 全局台账落盘（单文件 registry.json 或按域分片 [待核验: 规模>100 条时分片]）
│   │     原子: 执行=建台账+从存量回执回填 3 条历史缺口; 判据=grep 可查到回填条目
│   └── A3 rework 前强制查台账机制
│         原子: 执行=门禁脚本 rework-gate.py（rework 动作前查 registry, 命中同类缺口未 rework=block）;
│               判据=负例: 造一条未 rework 缺口→脚本 exit 1; 正例: 已 rework→exit 0
├── B 记忆写入裁决（缺口②, D 11-19 架构: 检索层纯 hook, 写入裁决需模型）
│   ├── B1 写入裁决协议（什么证据允许写入长期记忆/谁裁决/冲突消解规则）
│   │     原子: 执行=写 protocol.md（裁决输入=候选记忆+证据引用; 输出=allow/reject+理由）;
│               判据=协议含 3 个 worked example（1 allow/2 reject）
│   ├── B2 裁决执行器（本地 27b 走 8787 API, 输入=候选+证据, 输出=裁决 JSON）
│   │     原子: 执行=写 adjudicate.py; 判据=3 个 worked example 跑通且裁决与协议一致
│   └── B3 写入 lineage 日志（CPB 式: 写入→暴露→后续采纳, 可回放验证写入改变了后续行为）
│         原子: 执行=lineage 日志 schema + 回放脚本（给定写入事件, 列出后续引用它的 run）;
│               判据=对 1 条真实写入回放, 输出非空引用链或显式"未被采纳"
├── C 接线（A+B 进闭环）
│   ├── C1 judge 回执→registry 自动入册（judge 发现缺口→写 registry, 不经人工）
│   │     原子: 执行=judge 回执解析钩子; 判据=跑一次 judge selftest→registry 新增条目
│   └── C2 cc ralph 执行线接入（任务卡+回执 schema, lead 跑回执脚本当门禁）
│         原子: 执行=任务卡集合落盘 tasks/closed-loop-agent/plan/; 判据=每张卡验收标准 100% 机器可验（lead 逐条跑）
└── D 军师接线（纠偏层, 已基本就位）
      原子: 执行=persona-advisor 输入加 registry+lineage 两文件指纹; 判据=军师一轮判断中引用了 registry 状态
            现状: 12-07 已拉活（双 cron resume, 停摆两天根因=enabled:false）
```

正交性自检：A(持久化存储)/B(写入裁决)/C(接线)/D(纠偏层) 独立可变——A 换存储格式不影响 B 协议，B 换裁决模型不影响 A schema。C 是 A∩B 的接口层（显式依赖已声明）。完备性：两缺口各自"做完判据"=A3 门禁可跑 + B3 回放可跑，均机器可验。

## 缺口清单

| 子项 | 缺什么 | 处置 |
|------|--------|------|
| A2 | 存量回执里历史缺口有多少条、分布几个域 | [待核验] 派 sub 扫 judge-receipts/ 统计 |
| A2 | 台账单文件 vs 分片的规模阈值 | [待核验] 按 A2 统计结果定 |
| B1 | "长期记忆"的边界=pfb 哪些文件算长期记忆（memory/ vs 项目 tasks/ vs 全局 MEMORY.md） | 需 D 裁或 Lead 按现有目录约定定 [待核验] |
| B3 | CPB lineage 的"暴露"事件在本地系统对应什么（=写入后哪轮 run 的 prompt 里出现了该记忆） | [待核验] 读 CPB arXiv:2609.30813 原文核定义 |
| C2 | arena 计划（TASK-PLAN-CLOSEDLOOP, 12-07 13:10 派发）是否已交付 | plan/ 目录空=未交付, 需重查 arena 会话或重派 |
| D | 军师输入加 registry 指纹的改动量 | 小（wake 脚本加 1 个文件到指纹+prompt）, 可逆 |

## 地基事实（12-07 已核）

| 事实 | 来源 |
|------|------|
| 两缺口是真缺口（轮内闭环已建成在跑, 缺的是跨轮持久化+写入裁决） | objfunc-signal-log.md 2026-12-07 盘点（一手核过 run→judge→rework 链路） |
| persona-advisor 已存在且 12-07 拉活（双 cron resume, 手动唤醒成功出判断） | 本轮工具输出（runs/advisor-20261207-135924.md） |
| 事件流主驱动断（advisor_tap 未挂 pre_verify 链, cron 是唯一驱动） | 本轮核 config.yaml pre_verify 段（只有 ralph/lead-ralph/think-guard） |
| cc ralph Stop hook 基建就位（pfb/.claude/settings.json + cc-ralph-stop.py 读 cc-state.json） | TASK-PLAN-CLOSEDLOOP.md 背景节（12-07 建档时核过） |
| 参考先例: CPB(arXiv:2609.30813) lineage + TAG(arXiv:2604.18206) 训练无关记忆控制环 | 任务卡引用, 原文未读 [待核验] |
