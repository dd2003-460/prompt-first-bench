# origin: ai · 2026-12-11 · pfb T0 分解 run 的派发/核验 SOP（宿主无关：DSH goal / cc ralph / 独立进程通用）

**为什么有这个文件**：DSH loop 配方 preset 需要一个入口让 agent 能跑 pfb 的 T0 测试。
SOP 放仓库（单一事实来源），preset 里只放指针——改测试流程只改这里，不动 DSH 配置。
基础设施 2026-12-11 已解耦（commit 1e921371d）：prompt 在 `s1/prompts/`（改 prompt 直接编辑文件），
LLM/检索/代码执行走 `s1/harness_backend.py`（默认 Local=8787，行为与历史 run 一致）。

## 路径（全部相对本目录 `oood-probe/`）

| 工件 | 路径 |
|---|---|
| runner | `oood-probe/run_t0_mech8.py <rep>`（rep=1,2,3...；输出已存在则跳过=幂等） |
| 输出 | `oood-probe/sm-t0-mech8-r<rep>.json` |
| 单 run 核验 | `oood-probe/verify_i1_i5.py <rep> <stdout_log>` |
| 跨 run 聚合 | `oood-probe/s1_s3_aggregate.py <rep...>`（≥3 个 rep 才有 S1-S3） |
| prompt 目录 | `oood-probe/s1/prompts/`（INDEX.md 有全量索引+占位符语法） |
| 冒烟（不烧 LLM） | `python3 oood-probe/s1/smoke_test.py`（任意 cwd，exit 0 即过） |

## 派发前检查（按序，任一不过先修再跑）

1. **LLM 后端活着**：`curl -s http://127.0.0.1:8787/v1/models | head -5` 非空。
   挂了 → 查 docker（容器有 watchdog 自动恢复，先看是不是真死）。
2. **无孤儿 run**：`pgrep -fl run_t0_mech8`。多个并发 run 会抢同一输出文件+各起浏览器
   → 内存耗尽 SIGKILL（2026-12-11 实证病根）。有旧进程先 `kill` 掉再起新的。
3. **冒烟过**：`python3 oood-probe/s1/smoke_test.py` exit 0（秒级，不消耗 LLM 额度）。
4. **单 run 时长预期**：~50-90 分钟（r2 wall=3281s, r3 wall=5113s, max_nodes=160）。

## 启动（长任务必须脱离会话）

```bash
cd /Users/a1-6/Desktop/workspace/pfb/experiments/stage-ablation/oood-probe
setsid nohup python3 run_t0_mech8.py <rep> > r<rep>_stdout.log 2>&1 &
echo $!  # 把真实 PID 记进 goal/todo，之后每次核验先 kill -0 探活
```

`setsid nohup` 是硬要求：普通 `&` 起的进程绑在当前进程组，会话/turn 结束会被回收
（2026-11-15 实证：6 个 run 全死，无 traceback 无 checkpoint）。

## 核验（三件事缺一不可，别只看日志停没停）

1. `ps -o pid,etime,command -p <PID>` 还在不在——进程没了就是没了。
2. `sm-t0-mech8-r<rep>.json` 的 mtime 是否新于启动时刻——产物落盘才算跑完。
3. 跑完后：`python3 verify_i1_i5.py <rep> r<rep>_stdout.log`，输出 I1-I5 逐项 PASS/FAIL。

## 验收判据（机器可验，详见 tasks/infra-uniqueness-20261211.md）

- **I1** 检索被调用且非空：日志 [ADAPTIVE-SEARCH]/[EGO-DIRECT]/[RECON] ≥1 次成功
- **I2** 核验被调用：verify 判定 + rework/edge-classify 触发 ≥1 次
- **I3** 代码执行被调用：[CODE]/calc ≥1 次（注意：runner 只跑到 verify 阶段不到 synthesis，
  分解 run 里 I3 结构性 out-of-scope，聚合时按此口径处理，不算回归）
- **I4** 分解正常完成：checkpoint json parseable，节点数>0
- **I5** 进程正常退出：exit 0（非 SIGKILL/-9）
- **S1-S3**（≥3 个 rep）：连续 3 次 I 层全过 / 0 次 SIGKILL-timeout-traceback / 无某工具零调用

### V 层：有效分解判据（D 2026-12-11 指令："cc/dsh 必须跑出有效的分解结果"）

**分解的定义（D 2026-12-11 定稿）**：分解 = 目标函数的递归变量分解。
树是代数表达式树：节点=变量（带操作性定义），边=代数关系（Σ 相加/乘/商），
叶子=可测量（有测量方法）。例：性价比 = a/b；价格 = 瞬时TCO + 非瞬时TCO；
性能 = 各部分之和。**数值只允许出现在叶子（测量点）**；中间节点是纯符号
关系，不该带算出来的数。判据：删掉所有叶子测量值后树仍是良定义表达式树
= 合格；删掉数值树就塌 = 分解和求解焊死了（r4 即此病：L2 带内联计算值）。

I 层验工具链跑通，V 层验**跑出来的分解本身有效**（正交第二层）。
`python3 check_decomp_validity.py sm-t0-mech8-r<rep>.json` 全过才算验收通过：
- **V1** 节点规模 n_nodes ≥ 50（低于=没展开）
- **V2** 层级覆盖 L1..L4 各 ≥1（缺层=断链）
- **V3** L1 顶层扇出 ∈[3,7]（红线0 扇出标准）
- **V4** 核验覆盖 verified 占比 ≥ 0.5（多数未核验=无效）
- **V5** claim 非空：100% 节点 claim ≥15 char（碎片=塌缩）
- **V6** L1 正交性：pairwise 2-gram Jaccard < 0.5（同义膨胀=塌缩）

数值核验范围（D 收窄：只验等式+有明确定义变量的量）：
`python3 verify_numeric_claims.py sm-t0-mech8-r<rep>.json` — 零 LLM/零上下文，
只查 ①显式产品链等式机械求值（算值≠写值=flag）②量级 sanity。**中间节点的
内联派生值不属于分解产物**，其算术错是"分解求解混淆"的症状，计入诊断不计
入 V 层 pass/fail（r4 实测：14 等式 7 错，全在内联派生值）。
⚠ 已知限制：r4 节点 schema 无 definition 字段，defgate missing_def 硬门禁
跑不了——schema 补 definition 是 r6 前置（见 tasks/infra-uniqueness-20261211.md）。

性质：V 层是**有效性下限门槛**（判"是不是垃圾/空/塌缩"），不是质量上限——
质量上限（对不对/覆盖 gold 多少）由 score_per_node_judge.py 管，两者正交。
阈值用 r4 单正例标定（n=1），是"明显无效"下界，非统计量。
r5 验收 = I1-I5 全过（I3 out-of-scope 除外）∧ V1-V6 全过，两层都写进 verdict。

### Q 层：质量提升度量（D 2026-12-12 裁决：机械=门禁，LLM judge=提升度量）

judge 分工定稿：机械层守算术/结构（pass/fail），LLM judge 管机械不可靠的语义
判断（覆盖/正交/方向一致）。`python3 score_per_node_judge.py --run sm-t0-mech8-r<N>.json --out pernode-v6-mech8-r<N>.json`
（52 节点 gold 覆盖判定，temp=0，~15min/run）。**基线：mech8-r1 覆盖 31/52=0.596**
（pernode-v6-mech8-r1.json）。r5 验收后补判 r4+r5，趋势 r1(0.596)→r4→r5 写进
verdict。同族 judge 偏差声明照旧：覆盖率仅相对有效，跨 rep 趋势可比，绝对值
不对外宣称。

## 失败处置

| 症状 | 处置 |
|---|---|
| SIGKILL/-9 | 先查孤儿进程（派发前检查 2）+ 内存 `vm_stat`；不是代码 bug 时别改代码 |
| traceback | 读 log 尾部；prompt 相关 → 查 `s1/prompts/` 最近改动（字节级回归基线 `/tmp/prompts-before.json`，21/21 sha256） |
| 0 节点/parse fail | checkpoint 文件在 `oood-probe/` 下按 qid 找；I4 fail 直接判 run 作废重跑 |
| LLM 超时 | 8787 端点查 watchdog；runner 自带重试，偶发不用管 |

## 改 prompt 的流程（解耦后）

1. 直接编辑 `s1/prompts/<file>.md|.tpl`（语法见该目录 INDEX.md）。
2. 重跑冒烟：`python3 s1/smoke_test.py`。
3. 字节级回归（对照 pre-refactor 快照）：21 项 sha256 全一致才算无行为变化；
   有意改 prompt 时更新快照并注明原因。
4. 跑一个 rep 验证 I1-I5。
