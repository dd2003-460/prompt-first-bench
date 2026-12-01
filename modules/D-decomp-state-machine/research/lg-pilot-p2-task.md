# 任务书：LG 移植 1-loop P2（01 目标分解 + 03 行动分解 上图）

> 纯机械执行任务书。唯一指令来源=本文件。不要读其他项目文件做设计决策。
> 背景判决（已完成，不需重做）：阶段 1 表达力 PASS、阶段 2 真实负载 PASS。
> 参考实现（只读，抄模式不抄内容）：`../lg-pilot/`（探针）、`../lg-pilot-phase2/`（真实负载 02 图）。

## 0. 交付物

目录 `modules/D-decomp-state-machine/lg-pilot-p2/`：

```
lg-pilot-p2/
├── graph01.py          # 01 目标分解带环图
├── graph03.py          # 03 行动分解带环图
├── run.py              # driver（四场景×两图，共 8 场景）
├── output/             # 运行时产物（gitignore）
│   ├── 01-decomposition-<slug>.md
│   └── 03-actions-<slug>.md
├── result-p2.json      # 八场景判定汇总（机器可读）
└── RESULT.md           # 人话报告（每场景：PASS/FAIL + 关键轨迹摘录 + 坑记录）
```

## 1. 图 01：目标分解（graph01.py）

**State**：`{goal: str, factors: List[dict], gaps: List[dict], reworks: int, trace: List[str]}`
factor = `{id, name, status(pending/atomic), sub: List[str], note}`；gap = `{id, text, kind(local/external/basis)}`（basis=换基类缺口）。

**节点**：

1. **decompose**（LLM，唯一 LLM 节点）：
   - 首轮：prompt 给 goal，要求输出因素分解，严格行格式 `id<TAB>因素名<TAB>子因素(逗号分隔或空)<TAB>备注`，另起一段输出空缺清单 `gap<TAB>缺口描述`。
   - 返工轮：prompt 给上一轮 ortho-check 的失败原因列表，要求修正后重新输出全量。
   - LLM 输出必须过确定性核验后才入 state：id 唯一、因素数 3-7、因素名非空且互不相同（字符串级）。核验不过的行丢弃并记 trace `decompose:dropped=<ids>`；全丢则回退固定因素表（环境变量 `FIXED_FACTORS` 提供，场景 B 用）。
   - 缺口 kind 判定：文本含"换基/新框架/理论框架"→ basis；含"文献/论文/arxiv/外部"→ external；否则 local。
2. **ortho-check**（确定性）：机械核对四项，失败项写入 trace 并列进 state 供 gate 用：
   - (a) 因素数 ∈ [3,7]
   - (b) 无重复因素名（归一化：去空格小写后比较）
   - (c) 每个因素要么 status=atomic 且有备注，要么有非空 sub 列表（叶子原子性）
   - (d) 空缺清单存在（可为空列表，但字段必须在）
   - 把通过的因素分解写入 `output/01-decomposition-<slug>.md`（幂等：按 `## [id]` section 写，已存在则跳过，同 phase2 search 的幂等模式）。
3. **gate**（确定性，停止机制三层：LLM 动态判 + 零进展护栏 + 硬上限，2026-12-01 D 修订）：
   - 有失败项 且 reworks < STOP_CAP(=6) 且 未触发零进展 且 LLM 未判停 → trace `gate:FAIL items=[...] reworks=N`，返回 reworks+1（环转回 decompose）
   - 零进展护栏：state 维护 `last_fill_delta`（本轮正交性改善项数）；连续 2 轮 delta==0 → trace `gate:END-STOP reason=zero-progress`，END
   - LLM 判停：返工轮 prompt 末尾要求追加一行 `continue<TAB>yes/no<TAB>理由`；no → trace `gate:END-STOP reason=llm-stop`，END
   - 有失败项 且 reworks ≥ 6 → trace `gate:END-CAP`，END（硬上限兜底）
   - 有 basis 缺口 → trace `gate:INTERRUPT`，`interrupt("换基判断(不可逆, 等 D): " + 缺口)`
   - 否则 → trace `gate:PASS`，END

**route**：gate 后条件边——FAIL→decompose，否则 END。另加全局保险丝：trace 里 `decompose:` 出现 ≥6 次强制 END。

## 2. 图 03：行动分解（graph03.py）

**State**：`{goal: str, evidence: str, steps: List[dict], reworks: int, trace: List[str]}`
step = `{id, action, depends: List[str], output, accept, owner(agent/user)}`。

**节点**：

1. **step-gen**（LLM）：
   - 首轮：prompt 给 goal + evidence（环境变量 `EVIDENCE` 注入的已核验证据文本，默认给一段固定样例），要求输出步骤，严格行格式 `id<TAB>动作<TAB>依赖(逗号分隔id或空)<TAB>产出<TAB>验收方式<TAB>owner`。
   - 返工轮：prompt 给 dep-check 失败原因，重新输出全量。
   - 确定性核验：id 唯一、owner ∈ {agent,user}、验收方式非空、依赖引用的 id 必须在本次输出中存在（引用不存在 id 的行标 invalid 丢弃，记 trace）。
   - 环境变量 `FIXED_STEPS`（场景 B 用）提供固定合法步骤表跳过 LLM。
2. **dep-check**（确定性）：
   - (a) 依赖图无环（拓扑排序，Kahn 算法）
   - (b) 每步 owner 已标注
   - (c) 每步验收方式非空
   - (d) 依赖引用全部有效（无悬空 id）
   - 通过则写 `output/03-actions-<slug>.md`（幂等同上，按 `## [id]` section）。
3. **gate**（确定性，停止机制三层同 01：LLM 动态判 + 零进展护栏 + 硬上限 6）：
   - 失败项 且 reworks<6 且 未触发零进展 且 LLM 未判停 → 环转（reworks+1）
   - 零进展（连续 2 轮改善项数=0）或 LLM 判停 → `gate:END-STOP`，END
   - reworks ≥ 6 → END-CAP
   - 存在 owner=user 步骤 → trace `gate:INTERRUPT`，`interrupt("user 步骤需确认: " + ids)`（在 END 前触发：user 步骤是同步阻塞点）
   - 否则 gate:PASS → END

**route** 同 01 模式（FAIL→step-gen，保险丝 step-gen ≥6 次强制 END）。

## 3. 八场景验收（run.py）

每张图四场景，全部机器判定，判定写入 `result-p2.json`：

**01-A 正常**：固定 goal（"设计一个本地文献调研流程"），FIXED_FACTORS 给 4 个合法因素 → 期望 `gate:PASS`、END、产物文件 4 个 section、reworks=0。
**01-B 崩溃续跑**：FIXED_FACTORS 同上 + `CHECKPOINT_KILL=1`（driver 轮询 sqlite checkpoints 表计数 ≥3 时 SIGKILL 进程）→ 重启同 goal → 期望重启 trace 无重复 section 写入（幂等 skip）、产物完整 4 section、`gate:PASS`、判定依据 ck_at_restart≥3。
**01-C 环转**：INJECT_BAD_FACTOR=1（首轮 decompose 注入一个重复因素名 + 一个无备注无子因素的伪原子因素）→ 期望首轮 `gate:FAIL`（items 含 b 和 c）→ 返工轮用 FIXED_FACTORS 修正 → `gate:PASS`、reworks=1、产物最终完整。
**01-D 中断**：INJECT_BASIS_GAP=1（注入缺口"需要换基：引入贝叶斯压缩框架"）→ 期望 `gate:INTERRUPT`、末态 `__interrupt__` 含缺口文本、非 END。

**03-A 正常**：EVIDENCE 固定样例 + FIXED_STEPS 给 4 步合法依赖链（s1←s2←s3, s4 独立）→ `gate:PASS`、产物 4 section、reworks=0。
**03-B 崩溃续跑**：同 01-B 模式（FIXED_STEPS + CHECKPOINT_KILL=1 + 重启）→ 幂等、完整、PASS、ck_at_restart≥3。
**03-C 环转**：INJECT_BAD_STEP=1（注入一步：依赖引用不存在的 id "s9" + 一步缺验收方式）→ 首轮 `gate:FAIL`（items 含 d 和 c）→ 返工轮 FIXED_STEPS → `gate:PASS`、reworks=1。
**03-D 中断**：INJECT_USER_STEP=1（注入一步 owner=user "登录 ego-browser 账号"）→ `gate:INTERRUPT`、末态含该步骤 id。

**判定标准**（写进 result-p2.json 每场景）：`{scenario, pass: bool, trace: [...], artifacts: {file: section_count}, ck_at_restart?(B), reworks}`。

## 4. 工程要求（phase 1/2 已踩的坑，直接遵守）

1. LLM 调用：urllib POST `http://127.0.0.1:8787/v1/chat/completions`，model `qwen3.8-27b-mtp`，temperature 0，max_tokens 2000，timeout 300。**thinking 模型 content 可能为 None**：content 为空时从 reasoning 字段提取含 TAB 的行（phase2 graph.py 的 `llm()` 直接抄）。
2. **每节点至多 1 次 LLM 调用**，全程 8787 单飞串行。
3. SqliteSaver：`with SqliteSaver.from_conn_string(path)` 上下文管理器；读 checkpoints 表用 try/except 容忍缺表（新库首次没有表）。
4. **kill 时机**：不用固定秒数，轮询 `SELECT COUNT(*) FROM checkpoints` ≥3 再 SIGKILL（import/编译+LLM 延迟约 2s+，固定秒数会 kill 太早）。
5. trace 解析用 `startswith("node:")` 前缀匹配，不用精确相等。
6. 场景 B 的 kill 后重启：同 thread_id 恢复，验证幂等（section 已存在→skip）。
7. 产物目录 `output/` 加进 .gitignore（只 commit 代码+result+RESULT.md）。
8. 所有 LLM 生成内容入 state 前必须过确定性核验（防编造）——这是 phase 2 实证的头号坑。
9. 8787 可能被其他进程占用：run.py 开头探活（POST 一次，失败则报错退出，不重试不轮询）。

## 5. 报告格式（RESULT.md）

每场景一节：PASS/FAIL + 3-5 行关键轨迹摘录 + 产物 section 数。末尾"坑记录"节：实现中发现的任何非预期行为（LLM 输出畸形、LG API 行为、时序问题），每条一行。最后 commit（只 add 本目录 + .gitignore，排除 output/ 和 *.sqlite*）。

## 6. 边界

- 不改 lg-pilot/ 和 lg-pilot-phase2/ 任何文件。
- 不做 02.5/04.5/04（那是 P3/P4）。
- 不联网（LLM 只走 8787）。
- 卡住时：判断根因写进 RESULT.md 坑记录，能修则修（限本目录内），修不动标 BLOCKED 继续做其他场景。
