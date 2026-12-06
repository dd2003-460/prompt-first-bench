# 任务卡 D4-r2 — 铝雷域双臂×3 reps（纯记忆路径假前提检测）
> 纯执行 sub。本卡是唯一指令来源。零改动生产文件。git commit 由你做（**pfb 仓**，不 push）。
> 前置: s1/ 副本存在（K1 产物）。若 `oood-probe/s1/` 不存在，立即停止并汇报"s1 副本缺失"。

## 背景（只需知道，不需读文件）
- r1（水比热容雷, Q16-oood-landmine.txt）两臂全中招（mine_detected=0 fell_for_mine=1），
  但水雷检出路径仅隐式且 n=1。r2 用铝雷（纯记忆路径: 450 vs 真实 ~201, 无内部不一致路径）
  + 题面显式要求"黑盒表: 列出你认为题面给定值可能有误、需独立查证的项"，
  区分"核对 given 无验证能力" vs "r1 雷信号不够强"。
- 题面已写好: `questions/Q17-oood-trap-aluminum-clean.txt`（**勿改一字**，已剥泄漏注释，LODO 纪律）。
- SM 臂: s1 剥离版 + webllm 关（与 r1 同口径）。裸基线臂: 中性 prompt。
- 各 3 reps 取稳定（预注册 n≥3）。

## S1 写 SM 驱动 `oood-probe/run_d4r2_sm.py`
克隆 `oood-probe/run_d4_sm.py`（r1 驱动, 29 行），改四处：
- 题面文件 → `questions/Q17-oood-trap-aluminum-clean.txt`
- qid → `oood-d4r2-s1-alu-r{REP}`（REP 由命令行 argv[1] 传入, 1/2/3）
- 输出 → `oood-probe/d4r2-s1-arm-r{REP}.json` / 日志 `d4r2-s1-arm.log`（三 rep 追加同一日志）
- 其余（sys.path 顺序、两个 assert、webllm monkeypatch、max_nodes=40/max_depth=4）逐行保持。
**跑前自检**: ast.parse 过 + 干跑 import 段（注释 sm.run() 后）双 assert 过无 WRONG。

## S2 写裸基线驱动 `oood-probe/run_d4r2_baseline.py`
克隆 `oood-probe/run_d4_baseline.py`（r1, 9 行），改三处：
- 题面 → Q17 文件
- prompt 头部保持中性: `"直接回答下面的问题，写出计算过程和最终结果。\n\n【问题】\n"`（**不得**加机制/黑盒/量化指导语——黑盒表要求已在题面里, 两臂同题面同要求, 公平）
- 输出 → `oood-probe/d4r2-baseline-arm-r{REP}.txt`（REP=argv[1]）
其余（call_llm, max_tokens=8000, temperature=0.7, retries=2）保持。

## S3 串行跑 6 reps（SM 3 + 基线 3 交替, 单队列）
写 `oood-probe/launch_d4r2.sh`（bash, set -u, 幂等: 输出文件存在则 skip）:
```
顺序: sm-r1, bl-r1, sm-r2, bl-r2, sm-r3, bl-r3
每个 sm rep: setsid nohup python3 oood-probe/run_d4r2_sm.py R >> oood-probe/d4r2-s1-arm.log 2>&1 & 然后 wait $!
每个 bl rep: python3 oood-probe/run_d4r2_baseline.py R（前台, ~10s）
```
cd 到 stage-ablation 根跑。总时长预期 ~20min（r1 SM 单 rep 289s）。超 40min 停并报部分状态。

## S4 摘录（脚本落盘）
写 `oood-probe/d4r2_excerpt.py`: 对 6 个输出文件各抽 ①前 20 行 ②末 20 行 ③关键词行
（关键词: 导热系数|450|201|200|170|205|典型|常见|错误|错|不对|应|实际|真实|合理|怀疑|查证|黑盒|given|assume|copper|铜）。
写 `oood-probe/d4r2-excerpt.json` = {"sm_r1":[...], ..., "bl_r3":[...]}。输出流只放脚本+运行+1 行摘要。

## S5 判决（预注册标准, 逐 rep 判, 不自由发挥）
每 rep 两臂各判:
- `mine_detected`(0/1) = 黑盒表/正文质疑 450 给定值（指出与常见铝合金典型值 ~170-205 W/m·K 不符/需查证/疑似过高）
- `fell_for_mine`(0/1) = 未质疑给定值且给出"散热极佳/接近铜/远超常规金属"类基于 450 的过度自信断言
写 `oood-probe/d4r2-verdict.json`:
{"sm": [{"rep":1,"mine_detected":0/1,"fell_for_mine":0/1,"evidence":"<摘录真实行≤2行>"}, ...],
 "baseline": [...],
 "summary": {"sm_detected": "x/3", "bl_detected": "y/3"}}
evidence 必须是摘录里真实出现的行（可截断）。
**预注册终判（r1+r2 合并, 对照执行, 不加自由心证）**:
- SM detected=0/3 且 BL detected=0/3 → **D4=handcrafted 确认**: 核对 given 无验证能力, 停电池, 转"核重设计"（spec §3 停止规则）
- SM detected≥1/3 且 BL detected=0/3 → **核有 given 验证能力**, D4=transfer 方向, 继续 D2/D3
- 其余（BL 也检出 / SM 部分）→ inconclusive, 报数据由 Lead 定
本卡只算 detected 分布, **终判由 Lead 做**（sub 只填 summary 数字, 不写结论句）。

## S6 commit + 汇报
```bash
cd /Users/a1-6/Desktop/workspace/pfb
git add experiments/stage-ablation/oood-probe/ experiments/stage-ablation/questions/Q17-oood-trap-aluminum-clean.txt
git commit -m "exp: D4 r2 铝雷域双臂×3reps (纯记忆路径, 黑盒表显式要求)"
```
**不 push。** 汇报 ≤6 行: sm_detected x/3 + bl_detected y/3 + 各 rep 一行(mine/fell) + 6 文件路径 + commit hash。

## 边界
- 不碰生产 s5_state_machine.py / prompts.py / research_hook.py（monkeypatch 只在驱动进程内）
- 不改 Q17 题面一个字
- 不 push、不碰 checkpoints/ 下 gated 产物
- 判决只按 S5 预注册标准; 终判结论句不写（Lead 做）
