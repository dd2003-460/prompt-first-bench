#!/usr/bin/env python3
"""gen_oc1_cards.py — 确定性生成 T0 gold OC-1 节 49 张 12 字段卡片。
机械字段(parent/share/bound/status_base/blackbox) 从 tree.md 树体解析；
语义字段(name/now/goal/gap/in/out/kind/res/test) 手写（不造点值）。
插入 OC-1 节（3 样例之后、节末 --- 之前），不动树体/变量表。
用法: python3 gen_oc1_cards.py [--write]   (默认 dry-run 打印机械解析)
"""
import re, sys

TREE = "/Users/a1-6/Desktop/workspace/pfb/bench/gold/tree.md"
WRITE = "--write" in sys.argv
text = open(TREE, encoding="utf-8").read()
lines = text.split("\n")

# ---------- 树体解析（机械字段） ----------
start = next(i for i, l in enumerate(lines) if l.strip() == "```" and i < 20)
end = next(i for i in range(start + 1, len(lines)) if lines[i].strip() == "```")
tree_lines = lines[start + 1:end]

NODE_RE = re.compile(r"^((?:[│├└─\s])*)(N-\d(?:\.\d+)*)\s+(.*)$")
nodes = []
stack = []
for l in tree_lines:
    m = NODE_RE.match(l)
    if not m:
        continue
    prefix, nid, rest = m.groups()
    depth = len(prefix)
    while stack and stack[-1][0] >= depth:
        stack.pop()
    parent = stack[-1][1] if stack else "-"
    stack.append((depth, nid))
    sm = re.search(r"(?<![\d.])(\.\d+)(?![\d.x])", rest)
    bm = re.search(r"(\d\.\d+)x", rest)
    bb = re.search(r"\b(B\d)\b", rest)
    kw = re.search(r"\b(split|leaf|stopped)\b", rest)
    sv = re.search(r"\b(S-[abc])\b", rest)
    if kw and sv:
        status = kw.group(0) + ":" + sv.group(0)   # leaf S-a / S-a leaf 都归一
    elif kw:
        status = kw.group(0)
    else:
        status = "?"
    bn = "■瓶颈#1" if "■瓶颈#1" in rest else ("■瓶颈#2" if "■瓶颈#2" in rest else None)
    nodes.append(dict(id=nid, depth=depth, parent=parent,
                      share=(sm.group(1) if sm else "-"),
                      bound=(bm.group(1) + "x" if bm else "-"),
                      bb=bb.group(1) if bb else None,
                      status=status,
                      bn=bn))

assert len(nodes) == 52, f"节点数 {len(nodes)} != 52"
MECH = {n["id"]: n for n in nodes}

# ---------- 手写语义字段（49 节点；样例 N-0/N-2.1/N-5.2 跳过） ----------
# 字段: name now goal gap in out kind res test
S = {
"N-1":      ("每小时持有成本","calc 输出（赢家配置）","$/h 标量","-","N-1.1 一次性 + N-1.2 持续性","c_hour","signal","$","摊销+电费 与父公式一致"),
"N-1.1":    ("一次性成本(资本)","calc 输出（赢家配置）","资本成本标量","-","购买价 + 三衰减机制","-","intermediate","$","(购买价−残值+期望损坏)/H 与父公式一致"),
"N-1.1.1":  ("购买价","calc 输出（赢家配置）","$ 标量","-","候选硬件清单","-","intermediate","$","卡价+主机价 与父公式一致"),
"N-1.1.1.1":("卡价","4200（gpu_price=price_each×n_cards）","$ 标量","-","硬件规格表","gpu_price","constant","$","price_each×n_cards 对照规格表；SHARED→N-1.1.2.2(损坏)"),
"N-1.1.1.2":("主机价","2000","$ 标量","-","L4 4 卡平台规格","host_price","constant","$","对照硬件规格表"),
"N-1.1.2":  ("价值衰减机制","三机制合计（见子节点）","三机制分解齐全","-","残值+损坏+波动差 三机制","-","intermediate","$","子项(resid/p_fail/σ_price)进祖父公式"),
"N-1.1.2.1":("残值率(连续,有drift)","0.40","标量 0-1 + 置信区间","无二手市场价格序列","持有期二手市场价格","resid","nuisance","-","期末回收价/购买价，需市场数据"),
"N-1.1.2.2":("损坏(离散)","0.20","标量概率 + 置信区间","-","自有 GPU 队列故障日志 / 公开 AFR 数据","p_fail","nuisance","-","三年窗口内损坏事件率（Meta AFR 9%/年新卡基线外推）"),
"N-1.1.2.3":("价值波动差(强drift)","待标定（宽度可达点值数倍）","区间宽度（可达点值数倍）","无价格时间序列","持有期二手市场价格时间序列","σ_price","measurement","$","价格序列波动幅度测量；非确定性项不入加法"),
"N-1.1.2.4":("摊销小时数","26280","小时标量","-","会计周期约定（3 年）","H","constant","h","3×365×24=26280h"),
"N-1.2":    ("持续性成本(运营)","calc 输出（赢家配置）","$/h 标量","-","整机功耗 × 电价","-","intermediate","$","与父公式一致"),
"N-1.2.1":  ("整机功耗","1.7","kW 标量","-","n_cards×tdp + 主机开销","power_kw","constant","kW","(n_cards×tdp+300)/1000 代入"),
"N-1.2.2":  ("电价","0.12","$/kWh 标量","-","地区电价","elec","nuisance","$","对照地区电价公开数据"),
"N-2":      ("有效利用率","0.35","标量 ±0.05","无任务日志","业务占空比 × 调度效率","u","signal","-","duty_demand×sched_eff 代入"),
"N-2.2":    ("调度效率","待标定（区间）","标量 ±0.05","无调度器日志","忙碌时长中真正干活占比","sched_eff","nuisance","-","调度日志忙时/干活时比"),
"N-3":      ("原始产出速率","calc 输出（赢家配置）","task/h 标量","-","t_task（N-3.1+N-3.2）","λ_raw","signal","task/h","3600/t_task 代入"),
"N-3.1":    ("prefill 时间","calc 输出（赢家配置）","秒 标量","-","prefill_FLOPs/tf_peak/mfu/tp_eff","t_prefill","signal","s","prefill_FLOPs/(卡数×tf_peak×mfu×tp_eff) 代入"),
"N-3.1.1":  ("prefill 计算量","594e12","FLOP 标量","-","2×参数量×序列长","prefill_FLOPs","constant","FLOP","2×27e9×5898 复算"),
"N-3.1.2":  ("峰值算力","71e12","FLOPS 标量","-","单卡峰值张量算力","tf_peak","constant","FLOPS","对照硬件规格表"),
"N-3.1.3":  ("MFU","0.45","标量 ±0.05","无 27B@3090 同硬件已发表 MFU","prefill profiling 实测 / 文献值","mfu","nuisance","-","nsys 实测 prefill MFU；外部经验带 0.38-0.55（AUDIT §三）"),
"N-3.1.4":  ("GEMM段(QKV/O/FFN投影)","compute-bound（M_seq≫ridge_AI）","compute-bound 判据 + 损失项量化","-","M_seq/ridge_AI/损失项","-","intermediate","-","M_seq≫ridge_AI→compute-bound（util≈mfu）"),
"N-3.1.4.1":("roofline定位","compute-bound（M_seq≫ridge_AI）","regime 判定","-","M_seq vs ridge_AI","-","constant","-","M_seq≫ridge_AI→compute-bound"),
"N-3.1.4.2":("利用率+损失","util≈mfu（高）","损失项量化","-","kernel launch/尾块/反量化时间","-","constant","-","profiling 各损失项占比"),
"N-3.1.5":  ("非GEMM段(softmax/norm/激活/KV写)","memory-bound（util_elem≪1）","memory-bound 判据","-","AI_elem/ridge_AI/η_bw","-","intermediate","-","util_elem=(AI_elem/ridge_AI)×η_bw≪1→memory-bound"),
"N-3.1.5.1":("roofline定位","memory-bound（AI_elem≈1≪ridge_AI）","regime 判定","-","AI_elem vs ridge_AI","-","constant","-","AI_elem≈1≪ridge_AI→memory-bound"),
"N-3.1.5.2":("利用率+损失","util_elem≪1（极低）","死时间量化","-","HBM 往返时间（GEMM 外）","util_elem","constant","-","profiling GEMM 外死时间占比"),
"N-3.1.6":  ("算子优化潜力","待测量","s/task 标量","无融合实测","非 GEMM 段占比 × HBM 往返时间","op_potential","measurement","s","op_potential≈(1−GEMM占比)×HBM往返 测量"),
"N-3.2":    ("decode 时间","calc 输出（赢家配置）","秒 标量","-","out_tok/W_bytes/kv_per_stream/bw/eta_bw/tp_eff","t_decode","signal","s","输出tok×(W+n×KV)/(卡数×bw×η_bw×tp_eff) 代入"),
"N-3.2.1":  ("权重字节","W4=14 / W8=27 / W16=54","GB 标量","-","quant 量化方案","W_bytes","constant","GB","27e9×bits/8 查表（W4=14/W8=27/W16=54）"),
"N-3.2.2":  ("每流 KV 字节","24.7","GB 标量","v5.1推翻(dense假设)","架构参数 46层/16KV头/128hd/fp16 [真值~10-17GB@128K待config]","kv_per_stream","constant","GB","闭式 2×46×16×128×65536×2B=24.7GB 复算[v5.1:历史锚非真值]"),
"N-3.2.3":  ("峰值带宽","936","GB/s 标量","-","单卡峰值显存带宽","bw","constant","GB/s","对照硬件规格表"),
"N-3.2.4":  ("有效带宽系数","0.80（唯象，与 gather 机制矛盾待裁决）","由子树导出（非黑盒输入）","唯象值 0.80 与 gather 机制矛盾待裁决","权重流/KV流 带宽测量","eta_bw","nuisance","-","η_mix=(W+n·KV)/(W/η_w+n·KV/η_kv) 实测链重算（AUDIT §三）"),
"N-3.2.5":  ("权重流访问模式","近峰值 BW（顺序大读）","近峰值 BW 确认","-","顺序大读访问模式","-","constant","GB/s","权重流顺序读→BW≈峰值（微基准）"),
"N-3.2.6":  ("KV流访问模式","gather stride 读（过程级）","gather 损失量化","-","gather 粒度/cache line","-","intermediate","-","KV读=gather(stride)×η_gather"),
"N-3.2.6.1":("gather 粒度失配","η_gather<1（读粒度≠cache line）","η_gather<1 机理确认","-","读粒度 vs cache line","-","constant","-","读粒度≠cache line→非连续访问（架构事实）"),
"N-3.2.6.2":("η_gather 有效带宽折损","待标定（η_gather）","标量 ±0.05","无微基准","gather 微基准测量","η_gather","measurement","-","gather 微基准：实际/峰值带宽比"),
"N-3.2.7":  ("L2 驻留判定","命中率≈0（reuse_dist≫L2_cap）","二元判定","-","reuse_dist vs L2_cap","-","constant","-","reuse_dist≫L2_cap→命中率≈0→直通HBM"),
"N-3.2.8":  ("M=1 瘦GEMM","M=1→GEMV（cuBLAS 向量核）","向量核利用率量化","-","batch=1/AI_gemv/ridge_AI/η","-","intermediate","-","M=1→cuBLAS向量核; util_vec=(AI_gemv/ridge_AI)×η"),
"N-3.2.8.1":("路由架构事实","vec_route：M=1→cuBLAS 向量核（已确认）","二元事实","-","cuBLAS 路由逻辑","vec_route","constant","-","M=1→向量核不走 TC（硬件事实，已确认）"),
"N-3.2.8.2":("算术强度定位","GEMV：AI_gemv≪ridge_AI→memory-bound","regime 判定","-","AI_gemv vs ridge_AI","-","constant","-","AI_gemv≪ridge_AI→深居 memory-bound"),
"N-3.2.8.3":("向量核利用率","util_vec=(AI_gemv/ridge_AI)×η（可推导）","标量（可推导）","-","AI_gemv/ridge_AI/η","util_vec","constant","-","util_vec=(AI_gemv/ridge_AI)×η 代入（roofline 恒等式）"),
"N-3.2.9":  ("batch 放大效应","n_opt=交叉点（regime 切换）","n_opt 定位","-","compute 方向 ∧ memory 方向","-","intermediate","-","n_opt=C1∩C2 交叉点（regime 切换）"),
"N-3.2.9.1":("compute方向","compute↑（n↑→GEMM 加厚）","compute 增幅量化","-","n↑→M↑→GEMM 加厚","-","constant","-","TC 利用率随 n 曲线"),
"N-3.2.9.2":("memory方向","memory↑（KV=n×kv_per_stream）","HBM 压力增幅量化","-","n×kv_per_stream","-","constant","-","KV 总量=n×kv_per_stream 曲线"),
"N-3.2.9.3":("最优batch交叉点","待测量（n_opt）","标量","无 sweep 实测","C1(compute)∩C2(memory) 交叉","n_opt","measurement","-","n sweep 实测 regime 切换点"),
"N-4":      ("任务通过率","0.68（phenomenological）","标量 ±0.05","无任务成功率数据","真实任务成功率日志","G_pass","nuisance","-","成功任务/总任务 统计"),
"N-5":      ("可行域","8×3 候选减排除","可行配置全集 pass/fail 判定","-","候选配置 8×3","feasible_set","constraint","-","C1∩C2 交集逐候选判定"),
"N-5.1":    ("显存容量门槛","calc 输出（n_cap）","并发上限标量","-","mem/W_bytes/kv_per_stream","n_cap","constraint","-","n_cap=floor((mem−W)/(n×KV)) 代入"),
"N-5.3":    ("缓存命中率","待标定","标量 ±0.05","无缓存遥测","KV 缓存读遥测","cache_hit_rate","nuisance","-","缓存读命中/总读 统计"),
}
SAMPLES = {"N-0", "N-2.1", "N-5.2"}

# ---------- dry-run: 打印机械解析 ----------
if not WRITE:
    print(f"{'id':<12}{'parent':<10}{'share':<6}{'bound':<8}{'status':<14}{'bb':<5}")
    for n in nodes:
        print(f"{n['id']:<12}{n['parent']:<10}{n['share']:<6}{n['bound']:<8}{n['status']:<14}{str(n['bb']):<5}")
    miss = [i for i in MECH if i not in SAMPLES and i not in S]
    extra = [k for k in S if k in SAMPLES]
    print(f"\n机械节点={len(nodes)}  手写spec={len(S)}  样例={len(SAMPLES)}")
    print(f"spec 缺(需补): {miss}")
    print(f"spec 多余(应为样例): {extra}")
    assert not miss, "有节点缺手写 spec"
    print("DRY-RUN OK — 加 --write 执行写入")
    sys.exit(0)

# ---------- 写入 ----------
cards = []
for n in nodes:
    nid = n["id"]
    if nid in SAMPLES:
        continue
    name, now, goal, gap, inn, out, kind, res, test = S[nid]
    status = n["status"]
    if status == "?":
        status = "measurement"  # N-3.1.6 树体只标 ■measurement，无 leaf/S-x 词
    if n["bb"]:
        status += f"   → 黑盒 {n['bb']}"
    if n["bn"]:
        status += "   ■ 全题瓶颈" + ("第 1" if "#1" in n["bn"] else "第 2")
    cards.append(f"""### {nid}  {name}
PARENT:  {n['parent']}
NOW:     {now}
GOAL:    {goal}
GAP:     {gap}
IN:      {inn}
OUT:     {out}
KIND:    {kind}
RES:     {res}
SHARE:   {n['share']}
BOUND:   {n['bound']}
TEST:    {test}
STATUS:  {status}""")

assert len(cards) == 49, f"卡片数 {len(cards)} != 49"
block = "\n\n" + "\n\n".join(f"```\n{c}\n```" for c in cards) + "\n"

oc = next(i for i, l in enumerate(lines) if l.startswith("## OC-1"))
anchor = next(i for i in range(oc, len(lines)) if lines[i].strip() == "STATUS:  leaf:S-a")
fence = next(i for i in range(anchor, len(lines)) if lines[i].strip() == "```")
new_lines = lines[:fence + 1] + block.split("\n") + lines[fence + 1:]
open(TREE, "w", encoding="utf-8").write("\n".join(new_lines))

t2 = open(TREE, encoding="utf-8").read()
oc2 = t2.index("## OC-1")
sec = t2[oc2:t2.index("\n---\n", oc2)]
cnt = sec.count("\n### N-")
print(f"OC-1 卡片总数: {cnt} (期望 52)  新增: {len(cards)}")
assert cnt == 52
print("OK — 写入完成，待跑 gold-check.py")
