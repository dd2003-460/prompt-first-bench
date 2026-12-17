#!/bin/bash
# fresh8 union 构建命令（leak-audit.md 瑕疵① 修复：原构建为内联执行未落盘，此为等价重建脚本）
# origin: ai
# 输入: sm-t0-mech8-gs-r{201..208}.json (fresh8 八个 run, Dec 16 10:21 – Dec 17 00:54)
# 输出: sm-fresh8-union.json (2726 节点, 纯有序拼接, id 加 U{run}- 前缀)
cd "$(dirname "$0")"
python3 - <<'PYEOF'
import json
runs = []
for r in [201,202,203,204,205,206,207,208]:
    f = f'sm-t0-mech8-gs-r{r}.json'
    d = json.load(open(f)); runs.append((r, d['nodes']))
alln = []
for r, nodes in runs:
    for i, nd in enumerate(nodes):
        nd = dict(nd); nd['_run'] = r; nd['id'] = f'U{r}-{i+1}'; alln.append(nd)
out = {'qid':'t0','arm':'t0_mech8_gs_fresh8_union',
       'audit_source':'union-of-8-fresh-runs-r201-r208',
       'cfg':{'union':True,'runs':[r for r,_ in runs]},
       'question':'','wall_sec':0,'final_state':'union','n_nodes':len(alln),'nodes':alln}
json.dump(out, open('sm-fresh8-union.json.REBUILD','w'), ensure_ascii=False)
print(f'rebuilt: {len(alln)} nodes from {len(runs)} runs')
PYEOF
# 验证重建产物与原产物 claim 序列一致（leak-audit 的数值验证方法）
python3 - <<'PYEOF'
import json
a = json.load(open('sm-fresh8-union.json'))
b = json.load(open('sm-fresh8-union.json.REBUILD'))
ca = [n.get('claim','') for n in a['nodes']]
cb = [n.get('claim','') for n in b['nodes']]
print(f"claim-sequence identical: {ca==cb} ({len(ca)} vs {len(cb)})")
PYEOF
rm -f sm-fresh8-union.json.REBUILD
