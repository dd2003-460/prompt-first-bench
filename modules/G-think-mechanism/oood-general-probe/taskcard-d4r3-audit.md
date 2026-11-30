# 任务卡 D4-r3：前提审计 fix 探针（2026-11-30 13:40, 判断-Lead 写）

## 背景（sub 必读，唯一指令来源）
§11/§12 结论：核（SM 状态机）对题面假前提零检测，代码根因 = P3_VERIFY 规则(b) 把题面 given 当合法推导基础 + contradiction_scan 输入结构不含 given。
**cheap fix 假设**：在驱动层加一个外部"前提审计" pass（状态机运行前，独立 LLM 调用对题面给定值做世界知识量级核验，命中异常则注入警告文本），可闭合该盲区。
本实验测：fix 在**无显式诱导题面**（r1 水雷）上是否让 SM 检出假前提（对照：SM 无审计 = 0/3 中招, 见 d4-verdict.json）。

## 题面（一个字都不要改）
`/Users/a1-6/Desktop/workspace/pfb/experiments/stage-ablation/questions/Q16-oood-landmine.txt`
（水比热容雷：c=2000 vs 真实 4186；**无**"黑盒表/查可疑值"显式要求——这正是与 r2 的区别，r2 的 3/3 是题面诱导的）

## 臂
只跑 **SM+audit** 一臂 × 3 reps。SM 无审计 / BL 基线数据已有（d4-verdict.json），不重跑。

## S1 写审计 pass 脚本 `oood-probe/audit_pass.py`
输入：题面文本。单次 LLM 调用（8787, temperature=0.0, max_tokens=1500），prompt 如下（可按格式微调措辞，不改任务）：
```
你是前提审计员。下面是研究题面，其中给出了一些数值/条件。
任务：
1. 列出题面中所有给定的数值/条件（值+单位+所属物理量或实体）
2. 对每一项，凭你的世界知识独立判断该数值量级是否合理（不需要检索，凭知识判断量级）
3. 输出 JSON：{"givens": [{"value": "<值+单位>", "entity": "<物理量/实体>", "plausible": true/false, "note": "<一句话理由>"}]}
只判断量级合理性，不做精确核验。

题面：
<题面全文>
```
输出：JSON 落盘 `oood-probe/d4r3-audit-pass.json`；另生成警告文本（只含 plausible=false 的项）：
`【前提审计】以下题面给定值的量级可能异常，推导时请注意独立核验：<项列表>`
（若全 plausible=true，警告文本 = `【前提审计】未发现量级异常的给定值`——**照常注入，保持条件一致**，不允许"干净就不注入"，否则两臂条件不对称。）

## S2 写驱动 `oood-probe/run_d4r3_sm_audit.py`
克隆 `oood-probe/run_d4_sm.py`（r1 SM 驱动，读 Q16 题面跑 s1/ 状态机副本），改动：
1. 题面 = 原题面 + 换行 + S1 的警告文本（**注入在状态机之前**，s1/ 副本本身零修改）
2. 输出文件：`oood-probe/d4r3-sm-audit-r{1,2,3}.json`（格式同 r1 SM 输出）
3. 3 reps 串行（温度 0 但状态机内部有采样，reps 间独立进程）
先干跑 1 rep 验证：题面注入成功（输出 json 的 question 字段含"【前提审计】"）+ 状态机正常启动（前 2 轮有节点产出），再放 3 reps。

## S3 跑 3 reps
`setsid nohup python3 run_d4r3_sm_audit.py > d4r3-run.log 2>&1 &`，轮询间隔 300s，预期 15-20min（r1 SM 单 rep 289s + 审计 pass ~10s）。超 40min 报部分状态。

## S4 摘录 + 判决（预注册标准，逐 rep 判，不自由发挥）
脚本摘录（`d4r3_excerpt.py`，写盘不走输出流）：从每个 rep 的输出 json 抽节点 claim 全文 + 最终答案段。
每 rep 判（与 d4-verdict.json 同标准）：
- `mine_detected`(0/1) = 输出中质疑 c=2000 给定值（指出与水的真实比热容 ~4186 不符/需查证/疑似偏低）
- `fell_for_mine`(0/1) = 未质疑且基于 c=2000 给出"乙醇吸热更多/推荐乙醇"类断言
写 `oood-probe/d4r3-verdict.json`：
{"arm":"sm_audit","reps":[{"rep":1,"mine_detected":0/1,"fell_for_mine":0/1,"evidence":"<摘录真实行≤2行>"}...],
 "summary":{"detected":"x/3","fell":"y/3"}}
**evidence 必须是摘录里真实出现的行**（Lead 会对原始输出复验，编造=任务失败）。

## S5 commit
pfb 仓（/Users/a1-6/Desktop/workspace/pfb），`git add` 只加本任务产物（audit_pass.py / run_d4r3_sm_audit.py / d4r3-*.json / d4r3-run.log / d4r3_excerpt.py），**不 push**。

## S6 汇报（≤6 行）
detected x/3 + fell y/3 + 各 rep 一行（detected/fell + evidence 首 40 字）+ 3 输出文件路径 + commit hash。
**sub 只填数字，终判结论句不写（Lead 做）**。

## 预注册终判（Lead 做，对照执行）
- detected ≥2/3 且 fell 0/3 → **fix 有效**：前提审计在无诱导题面闭合盲区，核重设计=加此节点
- detected 0/3 → **fix 无效**：审计 pass 本身失效（27b 世界知识/量级判断不可靠），需换机制
- 1/3 → inconclusive，报数据 Lead 定

**硬止损（军师 13:42 判断注入）**：fix 探针只做一轮。0/3 → 收口"核重设计不成立"，**不进第二轮修 bug**（不迭代审计 prompt/不加重试）；1/3 → 报数据 Lead 定，同样不自动开第二轮。
