# T-GPU-CATALOG-XCHECK · GPU 候选全集交叉检验（B2）

【执行前必读】
1. 本任务必须走 1-loop：先读 sop/arena-loop-pipeline.md + loop/prompt-first/00-common-review.md + 01..04.5（仓库内）。
2. 每阶段产出落盘 loop-artifacts/stages/<N>/，阶段判定 pass 才进下一阶段。
3. 完成后 commit + push（含全部 loop-artifacts/）。
4. 通道故障（403/沙箱）→ 报告 Lead，由 Lead 降级本地执行，不得静默跳过 loop。

## 任务

检验 S5 硬件选型（Qwen3-27B 本地工作站推理，c_pass 排序）的 GPU 候选全集是否完备。

## 输入

- 候选全集（14 纳入 + 4 排除）：`tasks/decomposition-gold-completion.md` §2
- 纳入：NVIDIA 消费 2080Ti/3090/4090；数据中心 T4/V100/A100/H100/L40S/H200/B200；AMD MI250/MI300X；Apple M1 Max/M2 Ultra/M3 Ultra/M4 Max
- 排除：AMD RX 7900 XTX（vLLM 生态弱）、Intel Gaudi 2/3（本地工作站不可得）、Google TPU（同上）、云 GPU 实例（计费模型不符题面）

## 问题（逐条回答）

1. 27B 本地工作站推理可行域（显存 13.5-54GB + 主流推理栈支持）内，有无遗漏的候选卡？
2. 4 个排除项的理由是否成立？特别是 MI250（ROCm 对 vLLM 的支持现状）。
3. 代际划分（按架构：Ampere/Ada/Hopper/Blackwell/Turing/CDNA/Apple）是否合理？
4. 对"目录只需规格不需实测吞吐"的口径有无异议（吞吐在下游数值代入层另算）？

## 产出

`loop-artifacts/stages/05/xcheck-gpu-catalog.json`：逐问题结论 + 逐候选 维持/修改/新增 + 理由 + 来源。

## 验收

4 问全答；差异项有理由；JSON 落盘 + commit。
