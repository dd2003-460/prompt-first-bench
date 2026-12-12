#!/usr/bin/env python3
"""gen_acceptance_report.py — r17/r18 接力验收报告 (2026-12-13, D 睡前指令)

读 r17/r18 树 + r18 日志 drain 段 + 值传播扫描回执, 生成 markdown。
诚实口径: r17/r18 是两次独立 LLM 跑, 差异含采样噪声; drain 净效果以
r18 日志内部的 before→after (同一次跑) 为准, 不是 r17 vs r18 的差。
"""
import json, os, collections
BASE = '/Users/a1-6/Desktop/workspace/pfb/experiments/stage-ablation/oood-probe'
os.chdir(BASE)


def load_tree(tag):
    p = f'sm-t0-mech8-gs-{tag}.json'
    if not os.path.exists(p):
        return None
    d = json.load(open(p))
    st = collections.Counter(n['status'] for n in d['nodes'])
    return {'n_nodes': d.get('n_nodes'), 'final_state': d.get('final_state'),
            'wall_min': round(d.get('wall_sec', 0) / 60),
            'rework': len(d.get('rework_events', [])), 'status': dict(st),
            'pending': st.get('pending', 0)}


def load_scan(tag):
    p = f'tasks/value-prop-stale-{tag}.json'
    if not os.path.exists(p):
        return None
    d = json.load(open(p))
    return {'revisions': len(d.get('revisions', [])), 'hits': len(d.get('hits', [])),
            'hit_ids': [(h['node_id'], h['kind']) for h in d.get('hits', [])]}


def drain_lines(tag):
    p = f'sm-t0-mech8-gs-{tag}-full.log'
    if not os.path.exists(p):
        return []
    return [l.strip() for l in open(p)
            if 'final-verify-drain' in l or 'stale-value' in l]


r17, r18 = load_tree('r17'), load_tree('r18')
s17, s18 = load_scan('r17'), load_scan('r18')
d18 = drain_lines('r18')

L = ['# r17/r18 接力验收报告', '',
     '# origin: ai · 2026-12-13 · D 睡前指令: 这些写入 goal, 明天验收', '',
     '## 背景',
     '- D 信号: "目前貌似连跑分解好的规划也没做到"',
     '- 根因: r13/r15/r16 全部 max_nodes 顶停, 终态 74-86 pending 从未被验证 (验证队列饥饿)',
     '- 修复 W0: 终态验证 drain (commit 567273ca3) — 主循环 STOP 后有界回收 pending (单批40/最多3批/零进展即停)',
     '- r17 = 旧代码基线 (无 drain); r18 = 新代码 (带 drain + 值传播扫描)', '',
     '## 终态对比', '| 指标 | r17 (基线) | r18 (带 drain) |', '|---|---|---|']

if r17 and r18:
    L += [f'| 节点数 | {r17["n_nodes"]} | {r18["n_nodes"]} |',
          f'| final_state | {r17["final_state"]} | {r18["final_state"]} |',
          f'| 耗时 | {r17["wall_min"]}min | {r18["wall_min"]}min |',
          f'| rework | {r17["rework"]} | {r18["rework"]} |',
          f'| **终态 pending** | **{r17["pending"]}** | **{r18["pending"]}** |',
          f'| verified | {r17["status"].get("verified",0)} | {r18["status"].get("verified",0)} |',
          f'| degraded | {r17["status"].get("degraded",0)} | {r18["status"].get("degraded",0)} |']
else:
    L.append('| (r17 或 r18 尚未落盘 — 接力未完成) | | |')

L += ['', '## drain 效果 (r18 日志内部 before→after, 净效果以此为准)']
if d18:
    L += [f'- `{l}`' for l in d18]
else:
    L.append('- (r18 日志无 drain 段 — 未跑完或未触发, 标 [残留])')

L += ['', '## 值传播一致性扫描', '| | r17 | r18 |', '|---|---|---|']
if s17 and s18:
    L += [f'| 修订对 | {s17["revisions"]} | {s18["revisions"]} |',
          f'| stale 命中 | {s17["hits"]} | {s18["hits"]} |',
          f'| 命中节点 | {s17["hit_ids"]} | {s18["hit_ids"]} |']
elif not (s17 or s18):
    L.append('| (扫描未跑) | | |')

L += ['', '## 验收判据 (D 明天核)',
     '1. [ ] r18 终态 pending 显著低于 r17 (drain 生效)',
     '2. [ ] r18 final_state 不再是 incomplete, 或 pending 有明确去向',
     '3. [ ] drain 有界 (≤3 批, 零进展即停) — r18 日志可见',
     '4. [ ] 值传播扫描在 r18 上可复现 (修订对 + stale 命中)',
     '5. [ ] 口径: r17/r18 差异含采样噪声, drain 净效果以 r18 日志 drain 段为准', '',
     '## 诚实声明',
     '- r17/r18 是两次独立 LLM 跑, 非确定性; 若 r18 未跑完 (进程被杀/vLLM 挂), 本报告标 [残留], 不假装完成。',
     '- 本 goal 只"看见"不"治好": drain 回收 pending 拿终态判定, 值传播 stale 只报告不触发 rework。']

report = '\n'.join(L)
out = os.path.join(BASE, 'tasks/acceptance-report-1213.md')
open(out, 'w').write(report + '\n')
print(f'wrote {out}')
