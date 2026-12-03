"""
graph01 解析/验证 helper (原 graph01.py 47-140, 330-389 行搬移, 逐行等价)。
"""
import os, re

def _is_gap_id(p0):
    p0 = p0.strip().lower()
    if p0.startswith("gap"): return True
    if len(p0) >= 2 and p0[0] == "g" and p0[1:].isdigit(): return True  # g1,g2,...
    return False

def _parse_factors(text):
    factors, gaps, llm_stop, subs = [], [], False, {}
    gap_mode = False
    sub_mode = False
    for ln in text.splitlines():
        ln = ln.strip()
        if not ln: continue
        low = ln.lower()
        if "===" in ln and "gaps" in low:
            gap_mode = True
            sub_mode = False
            continue
        if "===" in ln and "subs" in low:
            sub_mode = True
            gap_mode = False
            continue
        parts = ln.split("\t")
        p0 = parts[0].strip()
        if p0 == "continue" and len(parts) >= 2:
            llm_stop = parts[1].strip().lower() == "no"
            continue
        if gap_mode or _is_gap_id(p0):
            if len(parts) >= 2:
                gt = parts[1].strip()
                if gt and gt != "缺口描述":
                    kind = "local"
                    if any(k in gt for k in ("换基","新框架","理论框架")): kind = "basis"
                    elif any(k in gt for k in ("文献","论文","arxiv","外部")): kind = "external"
                    gaps.append({"id":p0,"text":gt,"kind":kind})
            continue
        if sub_mode:
            if len(parts) >= 4 and p0 and p0 != "一级id":
                subs.setdefault(p0, []).append(
                    {"name": parts[1].strip(), "deliverable": parts[2].strip(), "acceptance": parts[3].strip()})
            continue
        if len(parts) >= 2 and p0 not in ("id",""):
            fid, fn = p0, parts[1].strip()
            subs_row = [s.strip() for s in parts[2].split(",") if s.strip()] if len(parts)>2 else []
            note = parts[3].strip() if len(parts)>3 else ""
            if fn:
                factors.append({"id":fid,"name":fn,"status":"atomic" if note else "pending","sub":subs_row,"note":note})
    # 挂二级 work package 要素 (P0: 二级层质量)
    for f in factors:
        sd = subs.get(f["id"])
        if sd:
            f["sub_detail"] = {s["name"]: {"deliverable": s["deliverable"], "acceptance": s["acceptance"]} for s in sd}
    return factors, gaps, llm_stop

def _validate_factors(factors):
    fail = []
    if not (3 <= len(factors) <= 9): fail.append(f"a:count={len(factors)}")
    seen, dups = {}, set()
    for f in factors:
        n = f["name"].replace(" ","").lower()
        if n in seen: dups.update([f["id"],seen[n]])
        else: seen[n] = f["id"]
    if dups: fail.append(f"b:dups={sorted(dups)}")
    ba = [f["id"] for f in factors if f["status"]=="atomic" and not f["note"]]
    bp = [f["id"] for f in factors if f["status"]=="pending" and not f["sub"]]
    if ba or bp: fail.append(f"c:ba={ba}bp={bp}")
    drop = dups | set(ba) | set(bp)
    valid = [f for f in factors if f["id"] not in drop]
    return valid, sorted(drop), fail

def _write_artifact(goal, factors, gaps):
    os.makedirs("output", exist_ok=True)
    slug = os.environ.get("ARTIFACT_SLUG") or goal[:20].replace(" ","-")
    path = f"output/01-decomposition-{slug}.md"
    ex = open(path).read() if os.path.exists(path) else ""
    secs = []
    for f in factors:
        s = f"## [{f['id']}]"
        if s not in ex:
            sec = f"{s} {f['name']}\n- status: {f['status']}\n- sub: {', '.join(f['sub'])}\n- note: {f['note']}\n"
            sd = f.get("sub_detail")
            if sd:
                sec += "- sub_detail:\n"
                for nm, wp in sd.items():
                    sec += f"  - {nm}: 交付物={wp['deliverable']} | 验收={wp['acceptance']}\n"
            secs.append(sec)
    for g in gaps:
        s = f"## [gap:{g['id']}]"
        if s not in ex: secs.append(f"{s} {g['text']} (kind={g['kind']})\n")
    if secs:
        mode = "w" if not ex else "a"
        hdr = f"# 01 Decomposition: {goal}\n\n" if not ex else ""
        open(path, mode).write(hdr + "\n".join(secs))
    return path

_DIM_SUFFIXES = ("管理","控制","优化","保障","设计","策略")
_GENERIC_DIMS = {"性能","成本","价格","功耗"}  # 本就是合法分解维度, 不作约束升格检查

def _goal_dims(goal):
    """P10: 括号维度词提取公共函数 (_constraint_hits 与 coverage 检查共用, 保证两处口径一致)。
    括号组内按 /、,， 切分, 长度 2-6 且非 _GENERIC_DIMS 的词为维度词。"""
    dims = set()
    for grp in re.findall(r"[（(]([^）)]*)[）)]", goal):
        for tok in re.split(r"[/、,，]", grp):
            tok = tok.strip()
            if 2 <= len(tok) <= 6 and tok not in _GENERIC_DIMS:
                dims.add(tok)
    return dims

def _constraint_hits(goal, factors):
    """机械层: goal 括号内列出的预算/约束维度词, 若以'维度词+管理/控制'形式成为一级因素名 → 命中。
    例: goal 含'预算维度(整机价格/功耗/噪音)' → '噪音控制'/'功耗管理' 命中,
    '硬件性能'(性能为通用维度)与'成本结构'(结构不在后缀表) 不命中。"""
    dims = _goal_dims(goal)
    hits = []
    for f in factors:
        core = f["name"].strip()
        for d in dims:
            if core == d or (core.startswith(d) and core[len(d):] in _DIM_SUFFIXES):
                hits.append(f"{f['id']}:{core}~{d}")
                break
    return hits

_OOS_KW = ("不含","排除","不涉及","out-of-scope")

def _coverage_missing(goal, factors):
    """P10 完备性机械层: goal 括号声明的每个维度词, 必须被某一级/二级因素名覆盖(子串匹配,
    比 _constraint_hits 宽松: 不要求 _DIM_SUFFIXES 后缀), 或 goal 中显式 out-of-scope 声明
    (关键词与 d 同行或同括号组)。返回未覆盖维度词列表; 无括号维度词 → [] (空转不 fail)。"""
    dims = _goal_dims(goal)
    if not dims: return []
    names = []
    for f in factors:
        names.append(f["name"])
        names.extend(f.get("sub", []))
        for nm in (f.get("sub_detail") or {}): names.append(nm)
    oos = []
    for kw in _OOS_KW:
        for ln in goal.splitlines():
            if kw in ln: oos.append(ln)
        for grp in re.findall(r"[（(]([^）)]*)[）)]", goal):
            if kw in grp: oos.append(grp)
    miss = []
    for d in sorted(dims):
        covered = any(d in nm for nm in names)
        declared = any(any(kw in seg and d in seg for kw in _OOS_KW) for seg in oos)
        if not covered and not declared: miss.append(d)
    return miss

def _parse_challenges(text, valid_ids):
    """质疑按因素id定位: 首列必须是产物中真实存在的一级因素id。
    散文兜底: 首列不合规则, 从整行扫描首个出现的合法因素id。"""
    out = []
    for ln in text.splitlines():
        ln = ln.strip()
        if not ln: continue
        p = [x.strip() for x in ln.split("\t")]
        if len(p) < 4: continue
        sev = p[2].lower()
        if sev not in ("high","medium"): continue
        fid = p[0]
        if fid not in valid_ids:
            # 散文兜底: 从描述列扫描合法因素id
            cand = re.findall(r"[A-Za-z]{1,2}\d+", p[3] + " " + p[0])
            fid = next((c for c in cand if c in valid_ids), None)
        if fid is None: continue
        out.append({"id":fid,"axis":p[1],"sev":sev,"text":p[3]})
    return out

def _looks_no_defect(raw):
    """识别'无缺陷'真阴性散文: 含否定结论词, 且剔除否定短语后无任何实质缺陷标记。
    用于格式漂移时区分'真阴性(跳过重排)'与'散文漂移(需重排)', 省无效 LLM 调用。"""
    neg = ("无缺陷","没有缺陷","未发现","无明显","无问题","合格","通过审查","无需返工","no defects","no issues")
    if not any(n in raw for n in neg): return False
    stripped = raw
    for n in neg: stripped = stripped.replace(n, "")
    pos = ("失衡","空心","缺失","升格","粒度","覆盖","severity","high","medium","违反","错误","不足","遗漏","不一致","未覆盖","拍脑袋")
    return not any(p in stripped for p in pos)

def _rewrite_targets(chs, factors):
    """被质疑因素 + 依赖闭包(质疑文本引用的其他因素id, 如'R1是C1的子属性'→R1+C1)。"""
    ids = {f["id"] for f in factors}
    targets = set(c["id"] for c in chs if c["id"] in ids)
    for c in chs:
        for m in re.findall(r"[A-Za-z]{1,2}\d+", c["text"]):
            if m in ids: targets.add(m)
    return sorted(targets)
