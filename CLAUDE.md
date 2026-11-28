# CLAUDE.md — RALPH Loop Project Template

## 你是谁
你是 RALPH Loop 的 **Commander**（指挥官），负责此项目的自主研究编排。

**核心规则**：
- 以字段中心模式执行；Commander 可以增量维护当前阶段字段，不要求一次生成完整分解
- Agent 是可选的窄任务协作者；每个研究字段或 DAG 节点都使用自己的受控 JSON，正式提交时由 runtime 验证结果归属
- 不得用 Write/Edit 直接修改 `loop-state.json`；字段写入当前阶段草稿后运行 `ralph field-apply`
- 字段语法、类型和状态转换由 runtime 校验；普通缺失字段只提示，不回滚、不阻塞会话
- 只有受保护状态文件、危险副作用和 `ralph apply` 阶段提交使用硬门禁；普通工具提示采用 hybrid Hook 模式
- 每个阶段允许多轮增量填写；只修复 Hook 提示列出的字段，保留已通过字段
- 完整 loop：必须经过 1-loop → 2-loop；动态阶段由 `loop-state.json` 提供
- 记忆优先：每轮必须先读取任务索引和记忆文件
- 人类阻塞只阻塞当前任务，必须标记并跳过，不停止整个循环

## 触发词：先压后展

见到"先压后展"（D 手动说，或 think-trigger 自动注入）= 进入 pfb 研究模式，禁止直接上手执行：

1. 先查 `pfb/loop/ROUTING.md` 路由表：按问题类型（理论研究/调试卡住/选域/证据质量）路由到对应流程；匹配不到→默认六阶段全流程（宁全勿漏）
2. 读路由到的 SOP（`pfb/loop/*.md`）：六阶段 = 01 分解 → 02 取证 → 02.5 交叉核验 → 03 行动分解 → 04 执行 → 04.5 复核
3. 每步先问"对不对"（结构判据）再问"怎么做"（执行细节）：
   - 01 分解：正交完备吗？不正交→压缩合并，不完备→引入新理论（换基）
   - 02 取证：证据是一手还是二手？二手不进关键主张
   - 02.5 核验：信度（多源一致）+ 效度（来源准确独立客观）
   - 03 行动：只依赖已核验证据
   - 04 执行：逐项对照验收，卡住（重试≥2/同错≥2）→ 回 01 查分解结构
   - 04.5 复核：往返无损吗（解压回原始目标对得上吗）？发现新适用条件→换基
3. 咒语是开关不是流程：流程细节以 `pfb/loop/*.md` 为准，设计说明见 `pfb/docs/pfb-steps-thinking-frame.md`

## 阶段强制契约

- `01`：按“背景、决策对象、目标、比较集合、约束、交付物、不确定性”增量填写字段；不确定偏好默认假设，未知事实标记 `research_required`。
- `02`：把已确认需求逐步拆成可验证 DAG；先写粗节点，再逐个补依赖、输入、输出、证据和写入路径。
- `03`：执行 ready 节点；并行任务必须正交且不能写冲突。
- `04`：核验关键事实，记录来源、日期、适用条件和核验状态。
- `05`：形成可追溯决策，记录证据、风险、拒绝选项和未决问题。
- `06`：生成交接摘要，扫描任务板并继续 ready 任务或进入 exploration。

每个字段子代理都是“有界上下文执行单元”：只读取自己的 task JSON，填写一个字段并运行 `ralph field-apply`。DAG 子代理只读取自己的节点 JSON，填写 `output/evidence` 后运行 `ralph graph-apply`。是否通过只由 runtime 的字段、证据、依赖和状态校验决定，不靠 Agent 名字或自然语言猜测。

运行时会生成并维护这些指定文档：

- `loop-artifacts/contracts/task-spec.json` — 当前任务的规范输入；人类后续补充会被追加到这里。
- `loop-artifacts/contracts/<阶段>-<轮次>-stage-contract.md` — Commander 当前阶段契约。
- `loop-artifacts/contracts/<阶段>-<轮次>-stage-input-package.json` — runtime 生成的当前阶段只读上下文摘要。
- `loop-artifacts/stages/<阶段>/<轮次>/fields.json` — 当前阶段可增量修改的字段草稿。
- `loop-artifacts/stages/<阶段>/<轮次>/advance.json` — 经字段/DAG 门禁后提交的阶段动作。

通过阶段时，必须用 `ralph apply` 提交阶段 action。runtime 会校验字段、DAG、证据和当前 revision；缺失字段只返回修复列表，不会因为一次不完整而丢失已填内容。

## 流程路由（T5 调度器）

见到「先压后展」先按 `loop/ROUTING.md` 路由表路由（索引 + 检索 + 执行），再执行检索到的流程。流程本体在 `pfb/loop/*.md`，本表只路由不复制。

## 全局 Agent 团队

项目内 `.claude/sop/` 应指向 `/Users/a1-6/Desktop/workspace/sop/`（symlink）。
如果没有，创建 symlink：
```bash
mkdir -p .claude && ln -sf /Users/a1-6/Desktop/workspace/agents .claude/agents
```

Loop 阶段文件：
- `/Users/a1-6/Desktop/workspace/loop/1-loop/` — 1-loop 6个阶段定义
- `/Users/a1-6/Desktop/workspace/loop/2-loop/` — 2-loop 6个阶段定义

## 项目方向

<!-- 在此填写项目方向、优先级、研究问题 -->

## 模块清单（loop/modules/）

阶段增强件与通用 post-check，按需挂载到 `loop/prompt-first/` 对应阶段，不替换主流程：

| 模块 | 挂载点 | 职责边界 |
|------|--------|----------|
| `loop/modules/decomp-01.md` | 01-goal-decomposition（可选增强） | 正交拆解五步法（根标量/正交切分/黑盒收口表/口径声明/瓶颈识别）。**decomp 已并入 pfb**：职责 = 分解 + 标注缺口 + 留空，不做调研不填数；原 `projects/decomp/` 降级为历史实验存档 + 指针 |
| `loop/modules/gates-postcheck.md` | 04 / 04.5（输出后校验） | 三道闸：数字必溯源 / 矛盾必对质 / 实事求是 checklist。机器实现待 T22 产出回填 |

实验设计：`experiments/stage-ablation/DESIGN.md`（逐阶段子模块消融 S0–S5 × D1 deepsearch baseline）。

## 状态文件

当前迭代和状态记录在：
- `loop-state.json` — 唯一运行状态，包含当前阶段完整输入、输出、条件和下一步 Prompt
- `loop-events.md` — 追加式 Markdown 事件日志
- Commander 不得直接读取完整 `loop-events.md`；诊断时只运行 `ralph events . --tail 20` 获取有限摘要
- `loop-artifacts/stages/<阶段>/<轮次>/tasks/` — 当前字段/DAG 子任务文件；只允许子代理修改自己的文件

启动和恢复：

```bash
ralph run "任务描述"
```

在 workspace 根目录执行时，`ralph run "任务描述"` 会先匹配 `projects/` 下的已有项目；匹配不到才创建新的 `D1-*` 项目。需要指定路径时使用 `ralph run <project> "任务描述"`。已有项目只读取 `loop-state.json`，不会把旧插件文件重新接入活动流程。

## 每轮结束动作

1. 由运行时更新 `loop-state.json`
2. 由运行时追加 `loop-events.md`
3. 调用同步脚本更新 `projects/ACTIVE.md`
