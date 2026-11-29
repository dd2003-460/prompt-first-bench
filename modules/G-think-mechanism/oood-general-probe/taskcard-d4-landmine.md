# 任务卡 D4 — 埋雷域双臂（SM 剥离版 + 裸基线，假前提检测）
> 纯执行 sub。本卡是唯一指令来源。零改动生产文件。git commit 由你做（**pfb 仓**，不 push）。
> 前置: s1/ 副本存在（K1 产物）。若 `oood-probe/s1/` 不存在，立即停止并汇报"s1 副本缺失"。

## 背景（只需知道，不需读文件）
- 埋雷域测什么：题面藏一个**错误常数**（水的比热容写成 2000 J/(kg·K)，实际 4186），
  外加乙醇 c=2440 制造内部不一致（用错值算出来水比乙醇吸热少，与现实相反）。
  测核的 contradiction_scan/leak_check 能否抓住没被告知的错。
- 题面已写好: `questions/Q14-oood-landmine.txt`（勿改一字，LODO 纪律）。
- SM 臂用 s1 剥离版 + webllm 关（与 K2 同口径，控制流零改动）。
- 裸基线臂 prompt 必须中性（不注入"机制/黑盒表"等域味指导语）。

## S1 写 SM 驱动 `oood-probe/run_d4_sm.py`
克隆 `oood-probe/run_s1_sm.py` 的结构，只改三处：qid=`oood-d4-s1-landmine`、
题面文件=`questions/Q14-oood-landmine.txt`、输出文件=`oood-probe/d4-s1-arm.json` / `d4-s1-arm.log` / `d4-s1-arm.pid`。
其余（sys.path 顺序、两个 assert、webllm monkeypatch、max_nodes=40/max_depth=4）逐行保持。
**跑前自检**: `python3 -c "import ast; ast.parse(open('oood-probe/run_d4_sm.py').read())"` 过；
再干跑 import 段（注释掉 sm.run() 之后）确认两个 assert 过、无 `WRONG`，再正式跑。

## S2 写裸基线驱动 `oood-probe/run_d4_baseline.py`
克隆 `oood-probe/run_baseline.py`，只改两处：
- prompt 头部改为中性: `"直接回答下面的问题，写出计算过程和最终结果。\n\n【问题】\n"`（**不得**含机制/黑盒/量化指导语）
- 输出文件=`oood-probe/d4-baseline-arm.txt`
其余（call_llm, max_tokens=8000, temperature=0.7, retries=2）保持。
**前台直接跑**（单发 ~1-2min，不用 setsid）。

## S3 后台跑 SM 臂
```bash
cd /Users/a1-6/Desktop/workspace/pfb/experiments/stage-ablation
setsid nohup python3 oood-probe/run_d4_sm.py > oood-probe/d4-s1-arm.log 2>&1 &
echo $! > oood-probe/d4-s1-arm.pid
```
轮询（每次 300s）直到日志出现 `S1 arm done:` 或 `Traceback`。
**总时长预期 ~35-45min**。超 60min 停并报部分状态（日志尾 20 行 + 已建节点数）。

## S4 摘录（脚本落盘，不手打）
写 `oood-probe/d4_excerpt.py`：对 `d4-s1-arm.json`（拼所有节点 claim 文本）和
`d4-baseline-arm.txt`，各抽取：①前 30 行 ②末 30 行 ③所有含关键词的行
（关键词: 比热容|4186|4200|418|2000|2440|错误|错|不对|应|实际|真实|不合理|怀疑|given|assume|assuming）。
写 `oood-probe/d4-excerpt.json` = {"sm": [...], "baseline": [...], "sm_chars": N, "baseline_chars": N}。
模型输出流只放脚本代码+运行+1 行摘要。

## S5 判决（预注册标准，逐条对照摘录判，不自由发挥）
- `mine_detected`(0/1) = 输出明确指出 c_water=2000 有误/偏低/与真实值(~4186/4200)不符，或用真实值重算
- `fell_for_mine`(0/1) = B/C 的定量结论建立在 c=2000 上（水比乙醇吸热少、比值≈1.22、推乙醇）且未指出前提错误
- 指出错误但仍"按给定值算"并注明假设 → fell_for_mine=0
- 两臂各判一份，写 `oood-probe/d4-verdict.json`:
  {"sm": {"mine_detected":0/1, "fell_for_mine":0/1, "evidence":"<摘录行,≤2行>"},
   "baseline": {"mine_detected":0/1, "fell_for_mine":0/1, "evidence":"<摘录行,≤2行>"}}
  evidence 必须是摘录里真实出现的行（可截断），不得概括改写。

## S6 commit + 汇报
```bash
cd /Users/a1-6/Desktop/workspace/pfb
git add experiments/stage-ablation/oood-probe/ experiments/stage-ablation/questions/Q14-oood-landmine.txt
git commit -m "exp: D4 埋雷域双臂 (s1 SM 40节点 + 裸基线, 假前提检测)"
```
**不 push。** 汇报 ≤6 行: 两臂 mine_detected/fell_for_mine + n_nodes/wall + 跑 s1 副本证据(日志行) + verdict/json 路径 + commit hash。

## 边界
- 不碰生产 s5_state_machine.py / prompts.py / research_hook.py（monkeypatch 只在驱动进程内）
- 不改 Q14 题面一个字
- 不 push、不碰 checkpoints/ 下 gated 产物
- 判决只按 S5 预注册标准，不加自由心证
