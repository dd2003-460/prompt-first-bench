# origin: ai
# P5a 回执: LG 状态机确定性状态视图 (2026-12-03)

## 交付
1. `lg_status.py`（95 行，stdlib only）：`StatusWriter(goal, path)` — `update()` 落 stage/node/gap_count/rework_count/trace(最近5条)/summary(模板拼 `f"{stage} 进行中: {node}"`，不靠 LLM)，`event(kind, detail)` 追加 `{ts, kind, detail}`，kind∈{gate_pass, gate_fail_rework, interrupt, done}。原子写 tmp+rename；时间戳 `datetime.now().astimezone().isoformat()`。
2. 接线（最小侵入，只动 gate 节点函数）：
   - graph025.py +9 行：`_sw()` helper（4 行，路径 = 图目录 `output/lg-status-{ARTIFACT_SLUG|main}.json`）+ gate 三处 `_sw()` 调用（interrupt→event interrupt；gate FAIL 环转→event gate_fail_rework；gate PASS→update+event gate_pass）。
   - graph045.py +9 行：同构。
   - 未改节点拓扑、prompt、FORCE_FIXED 注入逻辑、run.py。

## 设计取舍：bridge 降级
roadmap §3 第 2 层原设计是 gate PASS→真调 `stage_advance`（stage-gate MCP）。降级为往同一 lg-status.json 追加 events 数组。理由：
- stage-gate 是另一套状态机系统（自己的 goal_id/阶段定义），pilot 图与它的 goal 无映射关系，真调会产生两套互相打架的状态源；
- 事件流（带 ts 的 gate_pass/gate_fail_rework/interrupt/done）已覆盖 stage_status 视图需要的全部信息（走到哪、卡在哪、环转几轮），人和其他工具直接读 json 即可；
- 保持 pilot 零外部依赖（stage-gate 挂了不影响图跑）。全管线串联时（P5 后续）再评估真桥接。

## selftest 输出原文
```
$ python3 lg_status.py --selftest
{
 "goal": "selftest-goal",
 "stage": "02.5",
 "node": "gate",
 "gap_count": 1,
 "rework_count": 2,
 "trace": [
  "t0",
  "t1",
  "t2"
 ],
 "events": [
  {
   "ts": "2026-12-03T17:19:29.091191+08:00",
   "kind": "gate_fail_rework",
   "detail": "items=['a']"
  },
  {
   "ts": "2026-12-03T17:19:29.091479+08:00",
   "kind": "interrupt",
   "detail": "single_source=['c2']"
  }
 ],
 "summary": "02.5 进行中: gate",
 "updated_at": "2026-12-03T17:19:29.091483+08:00"
}
SELFTEST PASS
```
断言覆盖：9 字段齐全 / trace≤5 / events=2 且 kind 正确 / ts 可被 `datetime.fromisoformat` 解析 / 无残留 `.tmp` 文件。

## 025-D 场景回归（接线前后 ok 判定对比）
- 接线前基线（result-p3.json，P3 验收时落盘）：`{'025-A': True, '025-B': True, '025-C': True, '025-D': True, '045-A': True, '045-B': True, '045-C': True, '045-D': True}`
- 接线后重跑 025-D（FORCE_FIXED 注入，不耗 LLM）：`025-D_PASS=True`，TRACE 与基线一致（`cross-check:fixed reworks=0 | cross-check:injected-single-source | contradiction:n=3 fail=[]`），`ALL: {'025-D': True}`。
- 判定一致，无回归。且 interrupt 分支正确落了事件（见下样例 2）。

## 真实 lg-status 样例
`output/lg-status-main.json`（025-A 正常 PASS 路径，slug=main）：
```json
{
 "goal": "预算控制研究-交叉核验",
 "stage": "02.5",
 "node": "gate",
 "gap_count": 0,
 "rework_count": 0,
 "trace": [
  "gate:PASS"
 ],
 "events": [
  {
   "ts": "2026-12-03T17:19:40.589543+08:00",
   "kind": "gate_pass",
   "detail": "reworks=0"
  }
 ],
 "summary": "02.5 进行中: gate",
 "updated_at": "2026-12-03T17:19:40.589548+08:00"
}
```
`output/lg-status-d-interrupt.json`（025-D interrupt 分支）：
```json
{
 "goal": "预算控制研究-交叉核验",
 "stage": "",
 "node": "",
 "gap_count": null,
 "rework_count": null,
 "trace": [],
 "events": [
  {
   "ts": "2026-12-03T17:19:34.442502+08:00",
   "kind": "interrupt",
   "detail": "single_source=['c2']"
  }
 ],
 "summary": "",
 "updated_at": "2026-12-03T17:19:34.442507+08:00"
}
```
注：interrupt 分支只有 event 没有 update（gate 在 interrupt 前停下，无 PASS 可报），stage/node 为空是预期行为，不是 bug。

## 已知局限
1. **p2 的 01 分解图未接线** — 下一步 P5b 做（同模式：gate 节点加 `_sw()` 调用）。
2. 只有 gate 节点写状态（work/verify 节点未写）：D 看到的"当前节点"粒度 = gate 级，不是每节点级。roadmap 要求"每节点落盘"，若要节点级粒度需给 cross-check/contradiction 也加 update（每节点 +2 行，P5b 一并做）。
3. 状态文件按 ARTIFACT_SLUG 隔离，但同 slug 并发跑两线程会互相覆盖（pilot 场景单线程串行，暂不构成问题）。
4. `done` 事件类型已预留但当前无调用方（图跑到终态由 worker 落 result json，未触发 event("done")）——P5 串联时补。
5. summary 模板固定为 `"{stage} 进行中: {node}"`，比 roadmap 示例（"c3 矛盾未解释，环转第 2 轮"）信息量少；丰富模板（带 fail_items/reworks 细节）留 P5b。
