# design.md — retrieval-budget-expansion 改动设计（02-design · 2026-12-09）

原则：最小改动 + 可回滚。基线 = rework-t0 双臂裸 harness（rework_probe.py 186 行，commit 71ff18d96）。

## 核心设计决策（最高层质疑存活缺口的落地）

**族骨架只给族名+定义，不给族内型号**——这是"方法论示范"与"泄露答案"的分界：
- 给：五大族 = ①消费级(NVIDIA GeForce) ②数据中心(NVIDIA Tesla/Server) ③AMD ④Apple 统一内存 ⑤非NV非AMD(其他)
- 不给：族内具体型号（V100 在②族内，模型必须检索②族才能发现它）
- 效果：族级覆盖靠"对每族检索"的动作（general 机制），族内型号靠检索（补参数化知识缺口）。若模型跳过某族不查→该族型号全漏→checker v2 的族覆盖检查会抓。

## 改动项表（一项一文件，正交）

| # | 改动项 | 目标文件 | 改动描述 | 回滚 | 验证（前后对照） |
|---|--------|----------|----------|------|------------------|
| C1 | 检索工具接口 | `rework-t0/gpu_tool.py`（新建） | 封装 gpu-catalog 16 卡目录为查询接口：`query_family(family)->[{model,vram_gb,price_usd,...}]`、`query_model(model)->{...}`、`list_families()->[5族]`。数据源=`experiments/stage-ablation/gpu-catalog/catalog-{nvidia,amd-apple}.json`（V100 在场，$2500 锚定） | 删文件（新建，无副作用） | 单元自测：query_family("数据中心") 返回含 V100；query_model("V100") 返回 price=2500 |
| C2 | 预算旋钮 | `rework-t0/rework_probe_retrieval.py`（新建，fork rework_probe.py） | **文本协议**（非 function-calling，鲁棒不依赖 FC 能力）：模型在回复中输出 `<<QUERY family="数据中心">>` 或 `<<QUERY model="V100">>`，harness 正则提取→执行 gpu_tool→把返回结果作为下一条 user message 回填→模型继续。`--max-retrievals N`（默认 8）：每次 QUERY 计数，超预算返回"检索预算耗尽，请基于已有信息给结论"。检索调用落盘 transcript（query 参数+返回摘要+计数）。其余逻辑（checker/终止/oracle 对账）继承原 harness | 删文件 | 跑 1 轮：transcript 含 retrieval_calls 字段且计数递增；超预算时返回耗尽提示 |
| C3 | 族枚举 ICL | `rework-t0/prompt-retrieval-V0.txt`（新建，fork prompt-V0.txt） | 追加"族枚举协议"段：①先调 list_families ②对每族调 query_family ③对候选型号调 query_model 验证 ④跨族比较选 winner。附 1 个 few-shot 示范（虚构负载→族枚举→检索→选卡，不涉 T0 答案）。**族骨架=5 族名+定义，无族内型号** | 删文件 | prompt 含 5 族名 + 无 V100/3090 等具体型号字样（grep 负对照） |
| D1 | 双臂对照 | `rework-t0/RESULTS-retrieval.md`（新建） | 同 T0 题跑：arm-bare（原 rework_probe.py）vs arm-retrieval（rework_probe_retrieval.py），各 27b+qwen4。记录候选卡集合+族覆盖+V100 召回 | 删文件 | 出候选覆盖矩阵 diff（bare 3-5 卡 vs retrieval ?卡） |
| E1 | checker v2 族覆盖 | `rework-t0/checker_v2.py`（新建） | 族覆盖矩阵检查：答案候选须覆盖 ≥4/5 族（每族≥1 张）。负对照=构造漏②数据中心的候选→报 fail | 删文件 | 负对照：漏 V100 所在族→fail；全 5 族→pass |
| E2 | checker v2 常数来源 | `rework-t0/checker_v2.py`（同文件加函数） | "实测"字样必须带来源（URL/文件路径/测量命令），否则扣分。负对照=构造"实测 1500 tok/s"无来源→扣分 | 同上 | 负对照：无来源"实测"→flag；带来源→pass |
| E3 | checker v2 TCO/PD | `rework-t0/checker_v2.py`（同文件加函数） | TCO 完备性（摊销+电+故障 3 段至少 2 段）+ PD 分离是否提及（提及=加分，不提=中性不罚，因 T0 题面未强制 PD）。负对照=只给时租无摊销→TCO 不完整 flag | 同上 | 负对照：单段 TCO→flag；3 段→pass |

## 正交性核对

C1=数据接口 / C2=预算机制 / C3=prompt 方法 / D1=实验测量 / E1-E3=判分门禁——七项职责不重叠。
C 轨三项互依（C1 数据→C2 预算→C3 方法），但各自独立文件、独立回滚、独立验证。
E 轨三项同文件但函数正交（族覆盖/常数来源/TCO-PD 各查各的维度）。

## 验证矩阵（D 轨主实验）

| 指标 | bare 臂（基线已知） | retrieval 臂（待测） | 判据 |
|------|--------------------|--------------------|------|
| 候选卡数 | 27b=3, qwen4=5 | ? | retrieval > bare |
| 族覆盖（5族） | 27b≈2族, qwen4≈3族 | ? | retrieval ≥4/5 族 |
| V100 召回 | 0（两臂均漏） | ? | retrieval 臂 ≥1 臂命中=机制有效 |
| 检索触发率 | 0（无工具） | ? | >0 且 ≤预算 |
| 点值 vs oracle 0.627¢ | 27b=0.650, qwen4=0.9 | ? | retrieval 臂更接近 oracle |

## 依赖与顺序

C1→C2→C3（C 轨串行，C1 是数据基础）→ D1（需 C 轨全就绪）
E1/E2/E3 可与 C 轨并行（E 轨不依赖 C 轨，只依赖 checker 逻辑）
A/B 轨（sub 在跑）的 lit-survey 结果→回灌 C3 的 ICL 写法（若文献有 ICL 触发检索的最优 few-shot 格式，采纳）

## 不做的事（排除项，理由）

- 不做 RL/微调：D 问的是"prompt+ICL general 能否实现"，训练路线超出问题范围（且 mirromind 身份未明，B 轨查明后再议）
- 不做联网检索：默认本地 GPU 目录（离线可复现，V100 在场），web 作扩展项（C1 接口预留 query 可扩展）
- 不改原 rework_probe.py：新建 rework_probe_retrieval.py（fork），bare 臂基线文件保持不动（回滚=删新文件）
