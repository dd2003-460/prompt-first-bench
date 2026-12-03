# origin: ai
# T8 幂等键：派发前查重脚本（Hash(run_id, task_id, action_id) 防重复派发）回执

日期：2026-12-03 · 载体：sub-27b · 任务表行：T8（autonomous-reliability decomposition.md）

## 1. 台账 schema 实况（读了哪些文件、字段名）

派发前按要求先核一手台账，实际读到的：

| 文件 | 实际 schema |
|---|---|
| `modules/G-think-mechanism/autonomous-reliability/decomposition.md` | Markdown 任务表，列：任务 / 依赖 / 读行 / 写行 / commits / 载体。task id 形如 T1a/T6/T8（写在"任务"列开头），commits 列含 commit hash + 状态（如 `7f4f095a9 ✅`、`[待]`）。**无 run_id/action_id 字段**，派发身份靠"任务名 + commits 列"隐含表达。 |
| `modules/G-think-mechanism/autonomous-reliability/gap-log.json` | JSON，顶层 `{meta, gaps[]}`。gaps 元素字段：`id`（G01…G08）/ `desc` / `source` / `opened` / `status`（open/confirmed/refuted/resolved/superseded，枚举在 meta.status_enum）/ `cheap_probe` / `resolution_evidence`，resolved 的另带 `closed`。meta 含 `schema_version`/`origin`/`created`/`purpose`/`time_leak_disclosure`(P19)。 |
| `modules/G-think-mechanism/autonomous-reliability/gap-log-metrics.json` | 派生指标：`computed_at`/`n_gaps`/`n_open`/`n_judged`/`n_confirmed`/`n_resolved`/`n_refuted`/`hit_rate`/`format_compliant`/`errors`/`warnings`/`disclosure`。 |
| 其他 goal 的 gap-log | `find pfb -name 'gap-log.json'`（排除 .git）：**仅此一份**，无第二个 goal 的 gap-log。 |
| 派发相关旁证 | `sop/arena-dispatch-pending.md`（PENDING 派发记录，纯 md 叙述，无结构化三元组）；`modules/D-decomp-state-machine/scripts/dispatch_template.py`（派发参数构建器，输出 task_id/goal/context/priority，**无 run_id/action_id，无查重**）。 |

**结论**：现有"派发台账"是分散的 md 任务表 + gap-log json，**不存在统一 jsonl 台账，也没有 (run_id, task_id, action_id) 三元组的现存实例**。本脚本定义的 jsonl 台账格式（每行 `{run_id, task_id, action_id, ts, source}`）是未来统一台账格式；把现有 md/json 记录迁移进去是后续步骤，不在本次范围。

## 2. 脚本用法

脚本：`modules/A-eval-infra/mechanical-judgment/dispatch_dedupe.py`（python3，stdlib only：argparse/hashlib/json/subprocess/tempfile/datetime/pathlib）。

幂等键：`sha256(f'{run_id}|{task_id}|{action_id}')`。

```bash
# 查重（只读）：命中 → exit 1 + 打印命中行；未命中 → exit 0
python3 dispatch_dedupe.py --ledger dispatch-ledger.jsonl --check 'r1 T8 a1'

# 查重并登记：未命中时 append 新三元组（ts=ISO8601 带时区，source 默认 manual）
python3 dispatch_dedupe.py --ledger dispatch-ledger.jsonl --check 'r1 T8 a1' --record --source lead

# 自测
python3 dispatch_dedupe.py --selftest
```

行为细则：
- `--check` 必须恰好三段（空格分隔），否则 exit 2。
- 台账文件不存在视为空台账（首次使用友好）；坏 JSON 行或缺三元组字段 → 报错退出（不静默吞）。
- 查重时对台账行三元组做字符串化后再算 hash，容忍字段是数字类型。
- `--record` 仅在未命中时执行（命中路径 exit 1 直接返回，不会重复 append）。

## 3. Selftest 输出原文

```
$ --ledger /var/folders/rz/600h6jfd2cb59t4s90rw803c0000gn/T/dispatch-dedupe-selftest-bdbwifbn/ledger.jsonl --check r1 T8 a1 --record --source selftest
  exit=0
  OK: no duplicate for sha256=788cdce14f4250c73ca9a56b4f606f51510659be34138b122bd7c63b1e064300
  recorded: {"run_id": "r1", "task_id": "T8", "action_id": "a1", "ts": "2026-12-03T17:11:50+08:00", "source": "selftest"}
$ --ledger /var/folders/rz/600h6jfd2cb59t4s90rw803c0000gn/T/dispatch-dedupe-selftest-bdbwifbn/ledger.jsonl --check r1 T8 a1
  exit=1
  DUPLICATE DISPATCH REJECTED: sha256=788cdce14f4250c73ca9a56b4f606f51510659be34138b122bd7c63b1e064300
  hit line: {"run_id": "r1", "task_id": "T8", "action_id": "a1", "ts": "2026-12-03T17:11:50+08:00", "source": "selftest"}
$ --ledger /var/folders/rz/600h6jfd2cb59t4s90rw803c0000gn/T/dispatch-dedupe-selftest-bdbwifbn/ledger.jsonl --check r1 T8 a2
  exit=0
  OK: no duplicate for sha256=abeec06fda62a38f1998980b3de616c75d79e7e6a87fcbe83b7db0967abac1d4
SELFTEST PASS
```

三断言：①首次 check（--record）exit 0 且台账恰好 1 行 ✓ ②同三元组二次 check exit 1 ✓ ③不同 action_id check exit 0 ✓。selftest 走子进程调真实 CLI，验证的是实际退出码而非 mock。

## 4. 已知局限

1. **台账目前是分散的 md/json，非 jsonl**：decomposition.md 任务表（commits 列）和 gap-log.json 都不是 (run_id, task_id, action_id) 三元组结构。本脚本定义的是**未来统一台账格式**；迁移现有台账（从 md 任务表 + gap-log 抽取三元组灌入 jsonl）是后续步骤，不在本次范围。
2. **查重只认台账**：脚本无法对"散落在 md 里的历史派发"查重——台账未建立前，脚本防的是"统一台账启用之后的重复派发"。要防存量重复，需先做迁移。
3. **无并发锁**：两个进程同时对同一台账 check+record 存在 TOCTOU 窗口（check 都未命中 → 双 record）。单机 Lead 串行派发场景下可接受；若将来并发派发，需加文件锁（fcntl）或改用单写者。
4. **三元组语义由调用方保证**：run_id/task_id/action_id 的取值规范（什么算同一 run、action_id 怎么编号）本脚本不校验，只保证"字符串三元组相同 ⇒ 同 hash"。三元组命名不规范时查重会漏（如同一任务写成 T8 和 T8-idempotency-key 视为不同）。
5. **hash 只用于查重判定**：台账行本身存明文三元组（可 grep 可审计），hash 不落盘——保持台账可读性，代价是查重时全量重算（台账量级小，无性能问题）。

## 5. 交付物

- 脚本：`modules/A-eval-infra/mechanical-judgment/dispatch_dedupe.py`（新建，未动任何既有文件）
- 回执：本文件
- git commit：未做（Lead 统一提交）
