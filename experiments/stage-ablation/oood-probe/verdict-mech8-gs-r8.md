# r8 判决（T37 structure 臂首次验证）— 无效样本，两 bug 已修

# origin: ai · 2026-12-12 · 160 节点, 1709.9s, state=rework

## 结论：r8 的 structure 臂是安慰剂，T37 三个组件都没真正跑过

### Bug 1: `_cll` NameError（backend 重构引入，12-11 `1e921371d`）

`from harness_backend import call_llm  # ... as _cll` —— **`as _cll` 被写进注释尾巴**，
绑定的是 `call_llm`，6 个函数里却调 `_cll` → NameError。6 处全在 try/except 里 =
**静默死亡**（异常吞掉，函数当失败继续走）。

受影响函数：`_verify_parent_nodes`(T37-C) / `_rework` / `_rework_directed` /
`_rework_angle` / `_scan_contradictions` / `_t26_formula_rework`(T26 rework)。
r7 和 r8 日志各 90 次同样错误——**r7 的 rework 路径（除 T36 闭合 rework 外）也是死的**。
T36 闭合 rework（722 行）写法正确所以幸存 → r7 的 14% 修复率数字本身干净，
但"vs 历史 angle rework 6%"的对比里 r7 侧 angle 路径实际没跑过，对比无效。

### Bug 2: op_relation 覆盖率 0%（T37-A 失效）

STRUCTURE_FRAGMENT 确实注入了（gate 开），但它的"加个字段"指令被【格式】段的
固定 JSON 示例压掉——LLM 严格照 schema 输出，示例里没有的字段就不出。
探针（自由格式）完美标注 vs 生产模板 0% 的差异由此解释。
→ T37-B 的 "no tree-level closure violations" = **没有可判的节点**，不是通过。

### 修法（已 commit）

1. 6 处 import 修为 `from harness_backend import call_llm as _cll`（别名移出注释）
2. gate 开时机械把 `op_relation` 写进格式段字段清单 + JSON 示例（不靠 LLM 自觉）；
   gate 关时 prompt 字节不变（已验证：关时无 op_relation，开时字段清单+示例都有）

### 对既有结论的修正

- r7 的 14% 修复率：数字干净（T36 rework 路径幸存），但**只覆盖闭合错这一类**，
  不能推广为"具体反馈 rework 普遍有效"
- T37 至今没有一次有效验证。r9 = 修复后首个有效样本
- 教训：backend 重构的"18 个调用点"没跑过 rework 路径的冒烟——
  静默死亡型 bug（try/except 吞 NameError）靠"进程活着+有产出"检不出来，
  要靠日志里 error 行的 grep（90 次错误躺在日志里没人看）
