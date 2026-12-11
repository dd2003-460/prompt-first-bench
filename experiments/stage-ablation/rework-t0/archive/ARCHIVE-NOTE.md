# origin: ai
# 归档说明 — 2026-12-11

D 指令："去掉这个没工具的，只保留接入 harness 的工具"。

## 裁决
rework-t0 探针（扁平 round 循环，QUERY 静态单源目录 + 后加的 CODE 工具）下线，
T0 可靠性实验线只保留主线 s5_state_machine（节点级状态机 + 多源联网检索）。

## 资产去向
1. **CODE 工具**（沙箱 python 执行）已移植进主线：
   `s5_state_machine.py::synthesize_answer` 的 merge 步
   （SM_CODE_TOOL=0 可旁路回滚；返回 dict 新增 code_runs 字段留痕）。
   主线此前有多源检索但没有代码执行——数值全靠心算，9.2x 量级错的根因之一。
2. **counter_questions 反问层**：留在 archive/，未移植主线。
   移植点待定（主线 rework 反馈在 s5_pipeline rework 事件处），
   待主线 T0 run 观察"多源+CODE"下模型行为后再决定是否需要。
3. **results-d1/d2b/d2c/d3 + ret-q4-cq.log**：数据保留在原目录不删
   （memory 红线：探索记录只整理不删除）。

## 探针的历史结论（仍有效，已写入 diagnosis.md）
- 27b 对抽象指令（"怀疑一切"/"用工具"）只做文字表演不做行为改变 →
  需要机械谓词（harness 层强制执行），prompt 工程不够。
- q5f：CODE 工具可用且 prompt 明示，模型 0 次使用（依赖记忆/心算）。
  主线移植后若同样 0 使用，说明 27b 连"写代码块"这一步都不做，
  下一步才是"检测无 CODE 块→机械反问/强制"的谓词。
