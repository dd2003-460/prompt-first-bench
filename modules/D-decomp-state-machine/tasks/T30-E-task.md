# origin: ai
# T30 补充任务书（05-accept 回 03, 12-27）
# 验收 3/5 不达标 → 本任务书补齐: 端到端真 LLM run + B3 数值验证 + B4 报告装配

【执行前必读】
1. 本任务走 1-loop 简化链 (03 分解已在本卡, 04 执行=本地实验, 04.5 终审=verify.md 追加)
2. 每阶段产出落盘 (收据 json + verify.md 追加节), 完成后 commit + push
3. 通道声明: Lead 本地执行 (端到端实验需紧迭代调试, 同 B6 接线先例), 非 arena 一次性外包
4. 搜索声明: N/A (纯本地实验+已有数据, 无联网调研)

## 不达标项（05-accept 逐项对照结论）
1. 覆盖 ≥8/10: 当前最高 6/10 (r2 无门禁基线); B6 门禁冒烟只用了 mock rework, 真 LLM 端到端未跑
2. 数值验证 c_pass vs t0: B3 未跑
3. 报告装配 B4: 未跑
（独立性/可复现 两项已达标, 见 verify.md）

## 任务 E1: 端到端真 LLM run（B6 门禁 ON）
- 配置: cfg.use_coverage_gate=True, 其余同 r1-r3 既有配置 (temp 0.3, n≥3)
- 流程: 状态机完整跑 3 轮 (r1-r3 同题), B6 coverage_gate 环内拦截+定向 rework 全开
- 判据: 每轮记录 (a) 无门禁基线覆盖 (b) 门禁介入后最终覆盖 (c) rework 轮数+tokens 账
- 产物: sm-t30-b6on-27b-r{1,2,3}.json (收据, 含 rework_events)
- 预期对照: 基线 40% (12/30, 冷缓存复现 8e2005211) vs 门禁后覆盖 → 差值 = B6 净贡献
- 成本: 每轮 ~160 节点生成 + 门禁 judge (3 量×轮数) + rework, 27b 本地 ~9s/call, 单轮估 30-60 min

## 任务 E2: B3 数值验证（口径对齐先行）
**t0 锚点口径实测 (12-27 读 cost-point-v100.json 一手)**:
- t0 有: 电费 cny_per_hour=0.395 (batch2, 658W 负载均值 × 0.6元/kWh), 吞吐 115.4 tps
- t0 无: 资本折旧/维护/购买价 (纯电费口径, 无 CapEx)
- 口径差: t0 按 token (cny_per_mtok), 模型树根量按任务 (c_pass)
**裁决: B3 首版按"电费分量层"对齐, 不做根量 c_pass 直接比** (根量缺 CapEx 输入, 强行比=口径污染)
- 步骤: ① 从 E1 收据树提取电费分量公式 + 所需参数 (功率/电价/时长)
  ② 代入 t0 实测参数 (658W, 0.6元/kWh) → 模型推 cny_per_hour
  ③ 对照 t0 实测 0.395 元/h, 容差 = t0 自身测量噪声 (功率采样 0.2s 间隔, 估 ±10%)
- 判据: |模型-实测|/实测 ≤ 10% → PASS; 超差 → 定位是公式错还是参数错
- 残留: 根量 c_pass 全口径验证需补 CapEx 参数 (购买价/折旧年限) → 标 [残留-E2b], 不阻塞首版

## 任务 E3: B4 报告装配
- 输入: E1 收据树 + E2 数值对照 + B2c 覆盖读数
- 产出: modeling-report.md (公式树 + 覆盖表 + 数值验证表 + 口径声明 S88)
- 落盘: tasks/T30-modeling-report/report/ (verify.md 旁)

## 执行顺序与停机
E1 → E2 → E3 串行 (E2 依赖 E1 树, E3 依赖两者)。
E1 若 3 轮全 ABANDON (门禁 rework 无提升) → 记录负结果 (27b 组合层天花板实证), 跳 E2 改做分量层验证, E3 照常出报告 (负结果版)。
S95: rework 无硬顶, 但 E1 每轮 rework 轮数>5 时记告警 (成本监控, 不拦)。

## 验收（机器可查）
- E1: 3 份收据落盘 + 每份含 rework_events + 覆盖差值表 (基线 vs 门禁后)
- E2: 数值对照表落盘 (模型值/实测值/相对误差/PASS-FAIL)
- E3: report/ 下 modeling-report.md 含三表 (覆盖/数值/口径)
- 全过 → 回 05-accept 重验
