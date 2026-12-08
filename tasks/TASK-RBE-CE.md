# TASK-RBE-CE · retrieval-budget-expansion C/E 轨工程（2026-12-09）

【执行前必读】
1. 本任务必须走 1-loop：先读 sop/arena-loop-pipeline.md + loop/prompt-first/00..04.5
2. 每阶段产出落盘 loop-artifacts/stages/<N>/
3. 完成后 commit + push
4. 通道故障 → 报告 Lead 降级，不得静默跳过
5. （调研类任务必加）本任务需要联网搜索：N/A——本任务是工程实现，不联网，数据源全本地

## 任务
按 design.md 实现 C 轨（检索增强 harness）+ E 轨（checker v2），全部新建文件，不改原 rework_probe.py。

## 输入（已核验一手事实）
- 设计：`pfb/experiments/stage-ablation/rework-t0/design.md`（7 改动项 C1-C3/D1/E1-E3，含回滚+验证）
- 基线 harness：`pfb/experiments/stage-ablation/rework-t0/rework_probe.py`（186 行，fork 起点）
- 数据源：`pfb/experiments/stage-ablation/gpu-catalog/catalog-nvidia.json`（10 卡）+ `catalog-amd-apple.json`（6 卡），共 16 卡带 vram_gb/price_usd/source_url。V100 在场（price_usd=2500，Tesla Volta 族）
- 族骨架（5 族，只给族名+定义，**不给族内型号**）：①消费级(NVIDIA GeForce) ②数据中心(NVIDIA Tesla/Server) ③AMD ④Apple 统一内存 ⑤非NV非AMD

## 产出（逐项，全在 rework-t0/ 下）
1. `gpu_tool.py`：query_family(family)/query_model(model)/list_families()，数据源=上述 2 个 json。族映射按 vendor+generation 归 5 族
2. `rework_probe_retrieval.py`：fork rework_probe.py，加文本协议检索（模型输出 `<<QUERY family="X">>`/`<<QUERY model="X">>`，harness 正则提取→执行 gpu_tool→结果回填 user message→继续）+ `--max-retrievals N`（默认 8，超预算返回耗尽提示）+ transcript 记 retrieval_calls
3. `prompt-retrieval-V0.txt`：fork prompt-V0.txt，追加族枚举协议段（list_families→对每族 query_family→query_model 验证→跨族选 winner）+ 1 个虚构负载 few-shot（**不得含 T0 答案 V100/3090 等具体型号**）
4. `checker_v2.py`：E1 族覆盖（候选须 ≥4/5 族）+ E2 常数来源（"实测"须带来源否则扣分）+ E3 TCO/PD（摊销+电+故障 ≥2 段；PD 提及=加分不提=中性）。每项带负对照测试

## 验收（量化门禁）
- [ ] gpu_tool 单元自测：query_family("数据中心") 返回含 V100；query_model("V100").price_usd==2500
- [ ] rework_probe_retrieval 跑 1 轮（可 mock 或 dry-run）：transcript 含 retrieval_calls 且计数递增；超预算返回耗尽提示
- [ ] prompt-retrieval-V0.txt：含 5 族名；grep 负对照=不含 V100/3090/4090/A100/H100 等具体型号字样
- [ ] checker_v2 负对照：漏②数据中心的候选→E1 fail；无来源"实测 1500 tok/s"→E2 flag；单段 TCO→E3 flag
- [ ] 原 rework_probe.py 未改动（git diff 为空）

## 失败降级
- 文本协议正则匹配不稳（模型不输出 <<QUERY>>）→ 记录现象，改用更宽松正则或提示强化，不静默跳过
- 族映射歧义（某卡归哪族不清）→ 标 [待核验] 归最近族，记录理由
