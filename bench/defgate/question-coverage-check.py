#!/usr/bin/env python3
"""question-coverage-check.py — 题面覆盖检查（defgate 广度谓词，无 gold 验证器的一半）

与 decomp-gate-counter.py（深度：missing_def 叶子缺定义）互补：
  本脚本抓广度缺口 = 题面里应被建模的关键项，模型表完全没有引用（整个分支忘了建）。
T25 G4 的 gold 反馈同时驱动广度+深度生长；无 gold 场景用本谓词+missing_def 拼出
同构的可行动缺口信号（点名位置+点名动作，objfunc S70）。

两段式（正交）：
  1. 抽取（LLM，~9s，按题面 sha1 缓存）：模型自读题面列关键项 + 每项 2-4 个检索词。
     抽取 prompt 域中立（L2：换任何领域的题面都成立，不含域词汇）。
  2. 覆盖（两种模式）：
     默认=纯机械：每项的任一检索词出现在模型表 JSON 序列化中 = 该项被覆盖
     （ASCII 词大小写不敏感；CJK 词子串匹配）。
     --semantic=LLM 语义判（S71 生产版）：逐项判"实质处理"（有对应建模/计算/约束，
     不只是名词出现），消除词法版的同义词假阴性。角色分离：判官只看题面+清单+表，
     与生成 prompt 不同上下文。

输出 JSON：{question_sha1, items:[{item, terms, covered, evidence}], coverage:"6/7",
            uncovered:[item,...]}
--signal 模式：额外打印可行动反馈文本（中文数字计数，点名未覆盖项，不提 gold）。

用法: python3 question-coverage-check.py --question <题面.md 或 txt> --model <表.json> [--signal]
"""
import argparse
import hashlib
import json
import os
import re
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
CACHE_DIR = os.path.join(HERE, 'coverage-cache')
API = 'http://127.0.0.1:8787/v1/chat/completions'
MODEL = 'qwen3.8-27b-mtp'

EXTRACT_PROMPT = """下面是一道问题的题面。请列出：一份完整解答**必须处理**的关键项（关键概念/约束/给定量/目标），不超过 10 项。
每项给出 3-5 个可能的表述词（检索词），用于检查另一份文档是否引用了该项。
检索词必须覆盖三种粒度：
  1. 题面原词
  2. 原子子词（把原词拆成最短的有意义子词——完整词没出现但子词出现的也算引用）
  3. 常见同义或英译
只依据题面本身，不要引入题面外的知识。
严格输出 JSON：{{"items": [{{"item": "<关键项>", "terms": ["<词1>", "<词2>", ...]}}]}}
无围栏，无解释。

题面：
{question}"""

SEMANTIC_PROMPT = """下面是一道问题的题面、从题面抽出的关键项清单、以及一份公式分解表（JSON）。
请逐项判断：该关键项是否被这份表**实质处理**了（有对应的建模/计算/约束，而不只是名词出现）。
严格输出 JSON：{{"judgments": [{{"item": "<关键项原文>", "addressed": true/false, "reason": "<一句话>"}}]}}
judgments 的顺序和数量必须与关键项清单一致。无围栏，无解释。

题面：
{question}

关键项清单：
{items}

公式分解表：
{table}"""


def api_extract(question):
    body = json.dumps({'model': MODEL, 'temperature': 0.0, 'max_tokens': 4000,
                       'messages': [{'role': 'user', 'content': EXTRACT_PROMPT.format(question=question)}],
                       'chat_template_kwargs': {'enable_thinking': False}}).encode()
    req = urllib.request.Request(API, data=body, headers={'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=120) as r:
        out = json.loads(r.read().decode())
    text = out['choices'][0]['message']['content']
    m = re.search(r'\{.*\}', text, re.S)
    assert m, f'extraction 无 JSON: {text[:200]}'
    data = json.loads(m.group(0))
    items = data.get('items', [])
    assert items, 'extraction 空 items'
    for it in items:
        assert it.get('item') and it.get('terms'), f'bad item: {it}'
    return items[:10]


def api_semantic(question, items, table_blob):
    """语义覆盖判断（S71 生产版）：LLM 逐项判"实质处理"而非词法命中。
    角色分离：判官 prompt 与生成 prompt 不同上下文（这里只看题面+清单+表）。"""
    item_lines = '\n'.join(f'- {it["item"]}' for it in items)
    body = json.dumps({'model': MODEL, 'temperature': 0.0, 'max_tokens': 4000,
                       'messages': [{'role': 'user', 'content': SEMANTIC_PROMPT.format(
                           question=question, items=item_lines, table=table_blob)}],
                       'chat_template_kwargs': {'enable_thinking': False}}).encode()
    req = urllib.request.Request(API, data=body, headers={'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=180) as r:
        out = json.loads(r.read().decode())
    text = out['choices'][0]['message']['content']
    m = re.search(r'\{.*\}', text, re.S)
    assert m, f'semantic 无 JSON: {text[:200]}'
    data = json.loads(m.group(0))
    js = data.get('judgments', [])
    assert len(js) == len(items), f'judgments {len(js)} != items {len(items)}'
    return js


def extract_cached(question):
    os.makedirs(CACHE_DIR, exist_ok=True)
    qh = hashlib.sha1(question.encode()).hexdigest()[:12]
    cp = os.path.join(CACHE_DIR, f'items-{qh}.json')
    if os.path.exists(cp):
        data = json.load(open(cp, encoding='utf-8'))
        return data['items'] if isinstance(data, dict) else data
    items = api_extract(question)
    with open(cp, 'w', encoding='utf-8') as f:
        json.dump({'question_sha1': qh, 'items': items}, f, ensure_ascii=False, indent=1)
    return items


def _norm(s):
    return s.lower()


def check_coverage(items, table_blob):
    blob_l = _norm(table_blob)
    res = []
    for it in items:
        hit_term, ev = None, None
        for t in it['terms']:
            tl = _norm(t)
            if tl in blob_l:
                hit_term, ev = t, t
                break
        res.append({'item': it['item'], 'terms': it['terms'],
                    'covered': hit_term is not None, 'evidence': ev})
    return res


def render_signal(result):
    """可行动反馈文本（general-only：只报题面关键项的覆盖状态，中文数字计数）。"""
    CN = {0: '零', 1: '一', 2: '二', 3: '三', 4: '四', 5: '五',
          6: '六', 7: '七', 8: '八', 9: '九', 10: '十'}
    unc = [r['item'] for r in result['items'] if not r['covered']]
    n = len(unc)
    total = len(result['items'])
    lines = [f'题面覆盖: 你的公式表覆盖了题面 {CN[min(total, 10)]} 个关键项中的 {CN[min(total - n, 10)]} 个。']
    if n:
        lines.append(f'未覆盖 {CN[min(n, 10)]} 项：' + '；'.join(unc) +
                     '。请为每项补充对应的建模节点（含定义/公式），mechanism 字段须有实质内容。')
    else:
        lines.append('题面关键项全覆盖。')
    return '\n'.join(lines) + '\n'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--question', required=True, help='题面文件(.md/.txt)')
    ap.add_argument('--model', required=True, help='模型公式表 JSON')
    ap.add_argument('--signal', action='store_true', help='额外打印可行动反馈文本')
    ap.add_argument('--semantic', action='store_true',
                    help='广度判断用 LLM 语义判（S71 生产版）替代词法子串匹配')
    ap.add_argument('--out', help='结果 JSON 写出路径')
    a = ap.parse_args()
    qtext = open(a.question, encoding='utf-8').read()
    # 题面截取（通用规则）：有"## 题目"节则取该节；节内含"由 subagent"截断标记则截到标记前；否则全文。
    if '## 题目' in qtext:
        sec = qtext.split('## 题目', 1)[1]
        cut = sec.find('由 subagent')
        if cut > 0:
            sec = sec[:cut]
        qtext = sec.strip()
    table = json.load(open(a.model, encoding='utf-8'))
    blob = json.dumps(table.get('nodes', table), ensure_ascii=False)
    items = extract_cached(qtext)
    if a.semantic:
        js = api_semantic(qtext, items, blob)
        res = [{'item': it['item'], 'terms': it['terms'],
                'covered': bool(j.get('addressed')), 'evidence': j.get('reason', ''),
                'mode': 'semantic'} for it, j in zip(items, js)]
    else:
        res = check_coverage(items, blob)
    n_cov = sum(1 for r in res if r['covered'])
    result = {'question_sha1': hashlib.sha1(qtext.encode()).hexdigest()[:12],
              'items': res, 'coverage': f'{n_cov}/{len(res)}',
              'uncovered': [r['item'] for r in res if not r['covered']]}
    out = json.dumps(result, ensure_ascii=False, indent=1)
    if a.out:
        with open(a.out, 'w', encoding='utf-8') as f:
            f.write(out)
    print(out)
    if a.signal:
        print('--- SIGNAL ---')
        print(render_signal(result), end='')


if __name__ == '__main__':
    main()
