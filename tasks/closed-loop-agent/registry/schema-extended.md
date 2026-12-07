# gap-registry schema 扩展（只增不改）

# origin: ai · 2026-12-07 · closed-loop-agent 阶段 02-design

## 基线（冻结材料，不改）

台账：`modules/G-think-mechanism/rsi-pilot/gap-registry.yaml`，顶层 `gaps:` + `discarded:`。
条目字段（现状原样保留，本扩展不修改任何既有字段的类型/语义/必填性）：

| 字段 | 类型 | 说明 |
|------|------|------|
| `id` | str | 形如 `G<n>`，台账内唯一 |
| `node` | str | 缺口所属节点路径（如 `q9-budget-scan/watcher`） |
| `statement` | str | 缺口陈述 |
| `why_unrefutable` | str | 为何当前反驳不了 |
| `settles_with` | str | 什么证据定案 |
| `status` | enum | `frontier / open / resolved / partially_resolved / superseded / settled` |
| `retrieval_attempts` | list[str] | 已尝试的检索/取证动作 |
| `confidence_ceiling` | str \| null | 置信上限 |
| `registered` / `title` / `evidence` / `rule` / `resolution` / `settled` / `refs` | 混合 | 部分条目另有的登记/裁决字段，语义不变 |

## 新增字段（本扩展）

### 1. `rework`（对象，可选）

该缺口是否已触发过重做（即：是否已经针对该缺口执行过一轮返工/重做动作）。

```yaml
rework:
  attempted: true        # bool，必填（对象存在时）
  at_run: "r267"         # str，必填（对象存在时）；触发重做的那次 run/批次标识
  result: "重做后缺口仍在"  # str，必填（对象存在时）；重做结果一句话
```

- 类型：`{attempted: bool, at_run: str, result: str}`
- 必填性：**条目级可选**——条目可以完全没有 `rework` 键；一旦存在该键，三个子字段全部必填
- 缺省值：键缺失 ≡ `{attempted: false, at_run: null, result: null}`（消费方按"未重做"处理）
- 语义：`attempted: true` 表示该缺口已至少触发过一次重做；门禁（rework-gate）只认 `attempted: true` 为"已重做"，`false` 与缺失等价

### 2. `rework_attempts`（int，可选）

该缺口触发重做的累计次数。

- 类型：`int ≥ 0`
- 必填性：条目级可选
- 缺省值：`0`（键缺失 ≡ 0）
- 语义：与 `rework` 的关系——`rework_attempts` 是计数（可能多次重做），`rework` 是最近一次重做的记录；二者独立维护，`rework_attempts ≥ 1` 时 `rework.attempted` 应为 `true`（一致性约定，非硬校验）

## 向后兼容

- 旧条目无新字段 = 合法：`rework` 缺失按 `attempted: false` 处理，`rework_attempts` 缺失按 `0` 处理。台账现有 G1–G14 全部条目无需任何改动即符合扩展 schema。
- 既有字段零改动：本扩展不重命名、不删除、不收紧任何既有字段的约束。
- 消费方（rework-gate / register-from-receipt）读台账时对缺失新字段 fail-open（按缺省值），不因旧条目报错。

## 正交性声明

`rework` / `rework_attempts` 只描述"该缺口是否/几次触发过重做"这一事实，不依赖 `memory-write-protocol.md` 的任何内容；写入裁决协议也不消费这两个字段。两文件可独立回滚（各自删除）。

## 回滚

本文件为新增文件，回滚 = `git rm tasks/closed-loop-agent/registry/schema-extended.md`。
