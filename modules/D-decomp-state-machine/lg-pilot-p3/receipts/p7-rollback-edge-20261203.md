# P7 回退边回执 — P7a 部分完成（graph045 gate 信号源）· 2026-12-03

## 范围
P7a：graph045.py gate 节点加 repair_stage 判定（P7 回退边的 04.5 侧信号源）。
pipeline.py / run.py 未动（P7b 范围）。

## 改动清单（graph045.py，共 3 处，净增 11 行）
1. L7: `from typing import TypedDict, List` → 加 `Optional`
2. L25: schema S 加字段 `repair_stage: Optional[str]`（total=False，不破坏现有）
3. gate 节点（L179-188，regime interrupt 分支之后、fail 分支之前）：
   - 注入：`INJECT_MISSING_VERIFICATION=1` 且 `reworks==0` 时把 k2 的 refs 清空（模拟 03 产物缺验证工件；reworks==0 防环转重触发）
   - 判定：任一 conclusion refs 为空 → trace 记 `gate:REPAIR missing_verification=[...]` → 返回 `{"repair_stage": "03", ...}`
   - 无断点 → repair_stage 不设置（None）
   - missing_source 本期不实现（04.5 输入无 02 来源谱系，留 P7b 评估）

## 验收
1. **回归** `python3 run.py 045-A` → exit 0，PASS=True，trace 末行 `gate:PASS`，
   与改动前逐字节一致：`final-review:fixed reworks=0 | regime-check:n=3 fail=[] | gate:PASS`
2. **注入探针**（临时 worker 直跑，INJECT_MISSING_VERIFICATION=1，跑完已删）：
   ```
   TRACE: final-review:fixed reworks=0 | regime-check:n=3 fail=[] | gate:inject-missing-verification | gate:REPAIR missing_verification=['k2']
   repair_stage='03'
   ```
   断言 `repair_stage == "03"` 通过（PROBE_OK）。

## 卡点/备注
- 初版在 gate REPAIR 分支调 `_sw().event("gate_repair", ...)` 被 lg_status.py 的
  EVENT_KINDS 白名单拒绝（ValueError）。lg_status.py 不在 P7a 改动边界内，故删除该
  event 调用，判定信号走 trace + state.repair_stage（pipeline 层消费）。
  **P7b 注意**：若要在状态视图里留 repair 事件，需在 lg_status.EVENT_KINDS 加
  `"gate_repair"`（一行）。
- 注：sibling sub（P7b 侧）同期在本文件加了 `_repair_stage()` helper（读
  sources_map/unverified_refs 字段），与本改动共存无冲突；本改动是 P7a 要求的
  确定性 refs 判定 + 注入开关。

## 未做（P7b）
pipeline while 化 + 回退捕获 + 输入复位（repair_stage:None/unverified_refs:[]）+
run.py PIPE-E 场景 + 全场景回归。
