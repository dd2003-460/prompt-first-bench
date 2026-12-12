#!/usr/bin/env python3
"""gold-check.py — T0 gold tree.md 三问机械门禁（2026-12-10，D 指令：公式/变量/父拆 全核）

三问（对应 AUDIT-20261210.md §四）:
  Q1 公式分解: 每个节点有符号公式（终端节点 leaf/stopped=节点行声明符号; 非终端=块内含公式行且有符号）
  Q2 变量定义: 树中所有符号（token 别名归一后）⊆ 变量表
  Q3 父可拆性: 节点声明符号出现在祖先公式/节点行（中文量名经别名归一后子串匹配）；
              根节点与 N-5 约束域（喂共享 n，不进 c_pass 公式链）豁免

用法: python3 gold-check.py [tree.md]
退出码: 0=全绿, 1=有 FAIL。rework 反馈=逐行 FAIL 明细（字段级）。
"""
import re, sys

TREE = sys.argv[1] if len(sys.argv) > 1 else "tree.md"
text = open(TREE).read()
tree_block = text.split('```')[1]
lines = tree_block.split('\n')

# ---------- 解析 ----------
node_pat = re.compile(r'(?:├─|└─)\s*(N-[\d.]+)\s+(.*)$')
nodes = {}
cur = None
for i, ln in enumerate(lines):
    m = node_pat.search(ln)
    if m:
        cur = m.group(1)
        nodes[cur] = {'rest': m.group(2), 'line': i, 'block': []}
    elif ln.startswith('N-0 '):
        cur = 'N-0'
        nodes['N-0'] = {'rest': ln[4:], 'line': i, 'block': []}
    elif cur:
        nodes[cur]['block'].append(ln)

# token 级别名（ASCII 符号归一）— 定义在表解析前, canon 供表 key 归一
TOK_ALIAS = {
    'W': 'W_bytes', 'KV': 'kv_per_stream', 'MFU': 'mfu',
    'H': 'H_hrs', 'η_bw': 'eta_bw', 'prefill_FLOPs': 'prefill_flops',
    'BW': 'bw',
}
def canon(w):
    return TOK_ALIAS.get(w, w)

# 变量表: 键=去掉括号/方括号/花括号组后的首个 token
table = {}
in_var = False
for ln in text.split('\n'):
    if ln.startswith('| 变量'):
        in_var = True; continue
    if in_var:
        if not ln.startswith('|'):
            break
        cells = [c.strip() for c in ln.split('|')]
        if len(cells) >= 5 and cells[1] and cells[1] != '---' and not cells[1].startswith('变量'):
            key = re.sub(r'[(（\[{].*?[)）\]}]', '', cells[1]).split()[0]
            table[canon(key)] = cells  # key 也过 canon 归一, 与 Q2 归一后的符号对齐

# 中文量名 → 符号（Q3 祖先文本归一用，长词优先）
ZH_ALIAS = {
    '卡数': 'n_cards', '峰值TFLOPS': 'tf_peak', '峰值BW': 'bw', '输出tok': 'out_tok',
    '整机功耗': 'power_kw', '电价': 'elec', '主机价': 'host_price', '卡价': 'gpu_price',
    '购买价': 'gpu_price', '期末残值': 'resid', '残值': 'resid', '损坏': 'p_fail',
    '期望损坏损失': 'p_fail', '波动差': 'σ_price', '摊销小时数': 'H_hrs', '摊销': 'H_hrs',
    '业务需求占空比': 'duty_demand', '调度效率': 'sched_eff', 'MFU': 'mfu',
    '可用显存': 'mem', '电费': 'elec', '故障': 'p_fail', 'η_bw': 'eta_bw',
}
NOISE = set('''leaf split stopped constraint nuisance measurement SHARED SHARE S-a S-b S-c
B1 B2 B3 B4 B5 B6 B7 B8 F-A F-B F-E x GB s h W tok quant GBs GBps MBps MB MiB TB
GPU TCO TFLOPS TFLOP FP8 FP16 BF16 INT8 INT4 NVLink PCIe HBM L2 QKV FFN O
M M_seq AI AI_gemv AI_elem ridge roofline PASS FAIL v6 2x 2.02x 1.88x 1.43x 1.57x
8.00x 7.6x 1.20x 2.2x 2.0x C1 C2 drift 3600 task hour hours year years month months
second seconds minute minutes prefill decode stream streams streaming gather stride
weight weights activations activation shard allreduce ring bus width pin rate
effective peak share shares fraction ratio utilization util demand idle wait
required capacity cap compute communication comm bandwidth latency throughput
tokens token length len size bytes byte bit bits price cost power failures
failure_rate failure_prob residual resale secondhand market electricity energy
hourly monthly annual daily weekly per_token per_ktoken normalized norm adj adjusted
raw actual nominal real ideal best worst avg average mean median std variance
and or the of per each min max ceil via with without within between among about
above below over under left right top bottom inner outer internal external local
global static dynamic active passive primary secondary first second third next prev
previous last final initial start end begin finish input output inputs outputs read
write reads writes reading writing load loads loaded loading store stores stored
storing save saves saved saving send sends sent sending recv receives received
receiving transmit transmits transmitted transmitting forward backward reverse up
down on off yes no true false null nil none nan inf zero one two three four five six
seven eight nine ten hundred thousand million quarter half double triple quad batch
bound trade seq line cache kernel launch elementwise regime softmax memory f GEMM argmax
GEMV cuBLAS TC A B E F N S a b c d e g i o'''.split())
# 第八刀 (2026-12-13): 物理教科书符号/方法名/数学记号 —— 不是 gold 变量, 不进变量表。
# Coffin/Manson=Coffin-Manson 方法名; exp/dt/eV/vs/m/t/J/D/D_k/kT=标准数学与物理记号
NOISE |= set('''Coffin Manson exp dt eV vs m t T J D D_k _k kT'''.split())

SYMRE = re.compile(r'[a-zA-Z_][a-zA-Z_0-9]*|η_[a-z_0-9]*|σ_[a-z_0-9]*|λ_[a-z_0-9]*')
VALID_DECL = re.compile(r'[A-Za-z][a-zA-Z_0-9]*|η_[a-z_0-9]*|σ_[a-z_0-9]*|λ_[a-z_0-9]*')
MARKERS = {'leaf', 'split', 'stopped', 'constraint', 'nuisance', 'measurement', 'SHARED', 'SHARE'}

def syms_of(s):
    out = set()
    for m in SYMRE.finditer(s):
        w = canon(m.group(0))
        if w in NOISE or re.fullmatch(r'e\d+', w):
            continue
        out.add(w)
    return out

def formula_text(nid):
    nd = nodes[nid]
    parts = []
    for ln in nd['block']:
        s = ln.strip()
        if not s:
            continue
        if any(k in s for k in ('=', '≈', '≤', '≫', '≪', 'argmin', 'f(', '∧', '∩')):
            parts.append(s)
    return ' '.join(parts)

def normalize(s):
    for zh in sorted(ZH_ALIAS, key=len, reverse=True):
        sym = ZH_ALIAS[zh]
        if zh.isascii():
            s = re.sub(rf'(?<![A-Za-z0-9_ησλ]){re.escape(zh)}(?![A-Za-z0-9_])', sym, s)
        else:
            s = s.replace(zh, sym)
    return s

def declared_symbol(nid):
    rest = nodes[nid]['rest']
    for m in SYMRE.finditer(rest):
        t = m.group(0)
        nxt = rest[m.end():m.end()+1]
        if nxt and '\u4e00' <= nxt <= '\u9fff':
            continue  # CJK 粘连 (KV写 等), 不是独立符号
        w = canon(t)
        if w in MARKERS or w in NOISE or re.fullmatch(r'e\d+', w):
            continue
        if VALID_DECL.fullmatch(w):
            return w
    return None

def ancestors(nid):
    parts = nid.split('.')
    return ['.'.join(parts[:k]) for k in range(len(parts)-1, 0, -1)]

fails = []

# ---------- Q1 ----------
for nid in sorted(nodes, key=lambda x: (len(x.split('.')), x)):
    nd = nodes[nid]
    terminal = ('leaf' in nd['rest']) or ('stopped' in nd['rest'])
    decl = declared_symbol(nid)
    ft_syms = syms_of(normalize(formula_text(nid)))
    ok = bool(decl) if terminal else bool(ft_syms)
    if not ok:
        fails.append(('Q1', nid, '终端节点无声明符号' if terminal else '非终端节点无公式'))

# ---------- Q2 ----------
all_tree = ' '.join(nodes[nid]['rest'] + ' ' + ' '.join(nodes[nid]['block']) for nid in nodes)
for s in sorted(syms_of(all_tree) - set(table)):
    fails.append(('Q2', '?', f'符号 {s} 不在变量表'))

# ---------- Q3 ----------
for nid in sorted(nodes, key=lambda x: (len(x.split('.')), x)):
    sym = declared_symbol(nid)
    if not sym:
        continue
    ancs = ancestors(nid)
    if not ancs or 'N-5' in ancs:
        continue  # 根 / 约束域豁免
    found = False
    for anc in ancs:
        if anc not in nodes:
            continue
        hay = normalize(nodes[anc]['rest'] + ' ' + formula_text(anc))
        for tok, alias in sorted(TOK_ALIAS.items(), key=lambda kv: -len(kv[0])):
            hay = re.sub(rf'(?<![A-Za-z0-9_]){re.escape(tok)}(?![A-Za-z0-9_])', alias, hay)
        if re.search(rf'(?<![A-Za-z0-9_]){re.escape(sym)}(?![A-Za-z0-9_])', hay):
            found = True
            break
    if not found:
        fails.append(('Q3', nid, f'符号 {sym} 未出现在任何祖先公式/节点行'))

# ---------- 报告 ----------
print(f"节点数: {len(nodes)}  变量表: {len(table)} 符号")
if not fails:
    print("PASS: 三问全绿 (Q1 公式分解 / Q2 变量定义 / Q3 父可拆性)")
    sys.exit(0)
print(f"FAIL: {len(fails)} 项")
for q, nid, msg in fails:
    print(f"  [{q}] {nid}: {msg}")
sys.exit(1)
