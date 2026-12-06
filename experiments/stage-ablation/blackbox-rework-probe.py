#!/usr/bin/env python3
"""blackbox-rework-probe.py — T9 黑盒 rework 环端到端探针。

回答 D 12-06 之问：27b 在外部完备性反馈驱动下能否收敛到 missing=[]？
E1（runs-s5-sm-l4-disambig-synth-blackbox.json）是"原因明确+目标函数缺席"的一次性
生成：finish_reason=stop 非截断，但漏 5 个承重黑盒（N64/N78/N79/N101/N137）。
本探针把目标函数环（外部完备性反馈 → rework → 再查）真正跑起来。

机制（rework prompt = 喂外部反馈，不是从零重生）：
- 复用 E1 报告现有黑盒表作"已做部分"
- 明确告知 27b：外部检查发现 K 个被 verified 节点引用的承重黑盒未列入表
  （列 N-id + claim + 引用它的 verified 节点），要求按 ①②③④ 同样格式补进表
- 格式锚 = blackbox_closure.build_blackbox_prompt 的输出段
- 原因句保留（"不做黑盒收口 = 自信但可能错"）

流程：≤3 次 27b 调用（bound cost），每轮：
  调 27b（max_tokens=40000, temperature=0）→ 拼接扩展报告 →
  check_blackbox_completeness 重跑 → missing 为空则停，否则把新 missing 喂回下一轮。

输出：
- runs-s5-sm-l4-disambig-synth-blackbox-rework.json
  {extended_report, rounds:[{round, finish_reason, truncated, usage, elapsed_s,
   prompt_chars, content_chars, completeness, missing}], missing_sequence,
   converged, conclusion}
- stdout: 每轮 missing 集合 + finish_reason + 收敛结论

约束：不改 s5_state_machine.py / blackbox_closure.py / E1 原始 json；
27b 调用失败报错退出（exit 1），不假装成功。
用法: python3 blackbox-rework-probe.py
"""
import json
import os
import re
import sys
import time

import requests

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from blackbox_closure import build_blackbox_prompt, check_blackbox_completeness  # noqa: E402

BASE = "http://127.0.0.1:8787/v1/chat/completions"
MODEL = "qwen3.8-27b-mtp"
HERE = os.path.dirname(os.path.abspath(__file__))
TREE = os.path.join(HERE, "runs-s5-sm-l4-disambig.json")
E1 = os.path.join(HERE, "runs-s5-sm-l4-disambig-synth-blackbox.json")
OUT = os.path.join(HERE, "runs-s5-sm-l4-disambig-synth-blackbox-rework.json")
MAX_TOKENS = int(os.environ.get("PROBE_MAX_TOKENS", "40000"))
MAX_ROUNDS = 3  # bound cost：共 ≤3 次 27b 调用


def call_27b(prompt: str) -> dict:
    """调本地 27b。失败抛异常（上层 exit 1）。"""
    t0 = time.time()
    r = requests.post(BASE, json={
        "model": MODEL,
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0,
        "max_tokens": MAX_TOKENS,
    }, timeout=1800)
    dt = time.time() - t0
    r.raise_for_status()
    j = r.json()
    ch = j["choices"][0]
    msg = ch.get("message") or {}
    content = msg.get("content") or ""
    reasoning = msg.get("reasoning") or ""
    fr = ch.get("finish_reason")
    usage = j.get("usage") or {}
    print(f"[rework] 27b 返回: {dt:.0f}s, finish_reason={fr}, "
          f"prompt_tokens={usage.get('prompt_tokens')}, "
          f"completion_tokens={usage.get('completion_tokens')}", flush=True)
    return {"content": content, "reasoning": reasoning,
            "finish_reason": fr, "usage": usage, "elapsed_s": round(dt, 1)}


def _claim(n: dict) -> str:
    return (n.get("corrected_claim") or n.get("claim") or "").strip()


def _verified_refs(nodes: list, nid: str) -> list:
    """返回引用 nid 的 verified 节点 [(id, claim), ...]。"""
    pat = re.compile(re.escape(nid) + r"(?!\d)")
    out = []
    for m in nodes:
        if m.get("status") != "verified":
            continue
        blob = " ".join(filter(None, [m.get("claim"), m.get("corrected_claim"),
                                      m.get("evidence")]))
        if pat.search(blob):
            out.append((m["id"], _claim(m)[:160]))
    return out


def extract_bb_section(report: str) -> str:
    """从报告中切出 §黑盒收口 节（从含'黑盒收口'的 ## 标题行到下一个 ## 标题或文末）。"""
    lines = report.split("\n")
    start = None
    for i, ln in enumerate(lines):
        if ln.lstrip().startswith("#") and "黑盒收口" in ln:
            start = i
            break
    if start is None:
        return report
    end = len(lines)
    for j in range(start + 1, len(lines)):
        if lines[j].lstrip().startswith("## ") and "黑盒收口" not in lines[j]:
            end = j
            break
    return "\n".join(lines[start:end]).strip()


def build_rework_prompt(question: str, nodes: list, done_section: str,
                        missing: list) -> str:
    """rework prompt：喂外部反馈（已做部分 + 漏网清单 + 补漏指令 + 格式锚）。"""
    byid = {n["id"]: n for n in nodes}
    miss_lines = []
    for nid in missing:
        n = byid.get(nid)
        if n is None:
            miss_lines.append(f"- {nid}:（节点不存在于树中）")
            continue
        refs = _verified_refs(nodes, nid)
        ref_txt = "、".join(f"{rid}（{rc[:60]}）" for rid, rc in refs) or "未知"
        miss_lines.append(
            f"- {nid}（status={n.get('status')}, L{n.get('level')}）: "
            f"{_claim(n)}\n    被 verified 节点引用: {ref_txt}")
    miss_block = "\n".join(miss_lines)
    anchor = build_blackbox_prompt(question, nodes)
    return (
        f"你此前为一棵 300 节点推理部署决策树写了最终报告，其中 §黑盒收口 节如下"
        f"（这是你已完成的部分，其中的行全部保留，不要删改）：\n\n"
        f"===== 已做部分（§黑盒收口，原样保留）=====\n{done_section}\n"
        f"===== 已做部分结束 =====\n\n"
        f"【外部完备性检查结果——必须处理的反馈】\n"
        f"外部检查（纯图遍历，独立于你，不依赖你的自评）发现：以下 "
        f"{len(missing)} 个 degraded/pending 节点被 verified 节点引用（承重），"
        f"但没有列入你的承重黑盒表。漏掉承重黑盒 = 结论可靠性无法评估。\n\n"
        f"{miss_block}\n\n"
        f"【原因——为什么必须补】\n"
        f"不做黑盒收口 = 自信但可能错。上述节点的值直接进入 verified 节点的推导链，"
        f"不给它们的不确定区间，最终推荐结论的可靠性就无法评估。\n\n"
        f"【任务——补漏，不是重写】\n"
        f"把上述 {len(missing)} 个节点补进承重黑盒表，输出【完整更新后的 §黑盒收口 节】"
        f"（原有全部行 + 新增行，一行一个节点，第一列必须是原始节点 id 如 N64，"
        f"禁止自造标签），格式与已做部分完全一致：\n"
        f"① 承重黑盒表（节点 ID | 描述 | 影响路径）；\n"
        f"② 不确定区间表（每个黑盒一个有限闭区间，禁止 [0,∞) 这类空区间）；\n"
        f"③ 最便宜测量方法表；\n"
        f"④ 最坏值重算：把新增黑盒也取最坏值，重算 c_pass，判断最终推荐结论是否翻转；"
        f"若不翻转说明结论对该不确定性稳健，若翻转指出哪个黑盒最关键。\n\n"
        f"【格式锚（与首次生成相同的指令，保持一致）】\n{anchor}\n\n"
        f"【问题】\n{question}\n\n"
        f"直接输出更新后的 §黑盒收口 节全文（以 '## 黑盒收口' 开头），"
        f"不要输出报告的其他部分，不要输出解释性前言。"
    )


def main():
    with open(TREE) as f:
        tree = json.load(f)
    with open(E1) as f:
        e1 = json.load(f)
    nodes = tree["nodes"]
    question = tree["question"]
    assert len(nodes) == 300, f"expected 300 nodes, got {len(nodes)}"

    # round 0：E1 基线（不调 27b）
    baseline = check_blackbox_completeness(nodes, e1["response"])
    print(f"[rework] 基线(E1): total_degraded={baseline['total_degraded']}, "
          f"referenced_by_verified={len(baseline['referenced_by_verified'])}, "
          f"missing={baseline['missing']}", flush=True)

    rounds = []
    missing = baseline["missing"]
    done_section = extract_bb_section(e1["response"])
    current_report = e1["response"]
    n_calls = 0

    for rnd in range(1, MAX_ROUNDS + 1):
        if not missing:
            break
        prompt = build_rework_prompt(question, nodes, done_section, missing)
        print(f"[rework] round {rnd}: 喂回 missing={missing}, "
              f"prompt {len(prompt)} chars", flush=True)
        try:
            resp = call_27b(prompt)
        except requests.exceptions.ConnectionError as e:
            print(f"[rework] FATAL: 27b 连接失败: {e!r}", file=sys.stderr)
            sys.exit(1)
        except Exception as e:
            print(f"[rework] FATAL: 27b 调用失败: {e!r}", file=sys.stderr)
            sys.exit(1)
        n_calls += 1
        content = resp["content"]
        truncated = resp["finish_reason"] == "length"
        if truncated:
            print("[rework] WARNING: finish_reason=length —— 输出被截断！", flush=True)

        # 提取模型输出的更新节（从 '## 黑盒收口' 起；找不到就用全文）
        m = re.search(r"^#{1,3}\s*.*黑盒收口.*$", content, re.MULTILINE)
        new_section = content[m.start():].strip() if m else content.strip()
        # 拼接扩展报告：E1 原文的黑盒节替换为新节
        cur_lines = current_report.split("\n")
        start = None
        for i, ln in enumerate(cur_lines):
            if ln.lstrip().startswith("#") and "黑盒收口" in ln:
                start = i
                break
        if start is None:
            extended = current_report + "\n\n" + new_section
        else:
            end = len(cur_lines)
            for j in range(start + 1, len(cur_lines)):
                if cur_lines[j].lstrip().startswith("## ") and "黑盒收口" not in cur_lines[j]:
                    end = j
                    break
            extended = "\n".join(cur_lines[:start]) + "\n\n" + new_section + "\n" + \
                       "\n".join(cur_lines[end:])
        current_report = extended
        done_section = new_section

        comp = check_blackbox_completeness(nodes, extended)
        new_missing = comp["missing"]
        rounds.append({
            "round": rnd,
            "fed_missing": missing,  # 本轮喂给 27b 的 missing（check 之前的值）
            "finish_reason": resp["finish_reason"],
            "truncated": truncated,
            "usage": resp["usage"],
            "elapsed_s": resp["elapsed_s"],
            "prompt_chars": len(prompt),
            "content_chars": len(content),
            "completeness": comp,
            "missing": new_missing,
            "raw_response": content,
        })
        print(f"[rework] round {rnd}: missing 变化 → {new_missing} "
              f"(referenced={len(comp['referenced_by_verified'])}, "
              f"in_report={len(comp['in_blackbox_table'])})", flush=True)
        missing = new_missing

    converged = not missing
    if converged:
        conclusion = (f"收敛：{n_calls} 轮 rework 后 missing=[]，"
                      f"两层架构（激活层 prompt + 验证层 rework 环）端到端实证成立。")
    else:
        conclusion = (f"不收敛：{n_calls} 轮 rework 后仍 missing={missing}。"
                      f"rework 环需要更强强制（候选：逐节点强制行——对每个被 verified "
                      f"引用的 degraded/pending 节点逐一点名要求出表行；或分域分批补漏，"
                      f"避免一次性补太多导致注意力稀释）。")
    result = {
        "question": question,
        "baseline_e1": {
            "finish_reason": e1["finish_reason"],
            "completeness": baseline,
            "missing": baseline["missing"],
        },
        "rounds": rounds,
        "missing_sequence": [baseline["missing"]] + [r["missing"] for r in rounds],
        "extended_report": current_report,
        "converged": converged,
        "n_27b_calls": n_calls,
        "conclusion": conclusion,
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
    }
    with open(OUT, "w") as f:
        json.dump(result, f, ensure_ascii=False, indent=1)

    print("\n===== rework 环结果 =====")
    print(f"missing 序列: {result['missing_sequence']}")
    for r in rounds:
        print(f"round {r['round']}: finish_reason={r['finish_reason']}, "
              f"truncated={r['truncated']}, missing={r['missing']}")
    print(f"27b 调用次数: {n_calls} (≤{MAX_ROUNDS})")
    print(f"收敛: {converged}")
    print(f"结论: {conclusion}")
    print(f"扩展报告 + 每轮 completeness 已保存: {OUT}")


if __name__ == "__main__":
    main()
