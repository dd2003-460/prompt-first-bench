# data · landing-probe（物理位置登记，不搬迁）
# origin: ai · 2026-12-08

## 落盘
- `v6n6_run.log` — 2026-11-29 10:10，36 run（task1_q9scan + task2_judge70b × 18 变体），
  35/36 ok，尾部 DONE 行指向 `landing_probe_v6n6_raw_20261129.json`
- `v7_run.log` — 2026-11-29 10:45，36 run（T0_q9restart + T1_q9scan + T2_judge70b × 12 变体），
  34/36 ok，尾部 DONE 行指向 `landing_probe_v7_raw_20261129.json`

## ⚠️ 缺口
- 两个 log 引用的 raw JSON（landing_probe_v6n6_raw_20261129.json / landing_probe_v7_raw_20261129.json）
  **不在本目录**（目录内仅 2 个 log）。原始响应全文未落盘于此，只能从 log 的逐 run 摘录
  （completion 前若干字符）恢复部分内容。
- 评分/判决文件缺失：无 scoring、无 verdict 落盘（素材缺口：当时没写下）。
