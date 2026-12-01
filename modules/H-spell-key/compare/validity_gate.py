#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ValidityGate —— 把 P3_VERIFY 的"经验事实排除条款"抽成确定性判定节点（零 LLM）。

动机（stage02.5-v2 暴露的问题）：
  底座臂（完整 P3_VERIFY prompt）在 N12 上 3/3 判 verified，违反了自己 prompt 里
  白纸黑字的经验事实排除条款。根因：规则埋在自然语言说明里，靠 LLM 自觉遵循，
  在"需要精细判断"处被选择性忽略。

本节点的设计：
  LLM 只做它擅长的【有界分类任务】——把每条来源标 type、抽数值、判独立性；
  最终判定（verified/degraded/failed）由本模块【机械套用规则】得出，LLM 无法绕过。
  这样"经验事实无直接支持/多源一致时必须降级"就不再是一条"请求遵守的说明"，
  而是代码里强制执行的一条分支。

判定规则（逐字对应 P3_VERIFY，source=search 分支）：
  1. logic_ok == False                       -> failed（硬逻辑错误）
  2. 任一来源 type==contradictory            -> failed（与来源明确矛盾）
  3. 任一来源 type==direct                   -> verified（条件 a：直接支持）
  4. >=2 独立相关来源数值在容差内一致         -> verified（条件 c：多源一致）
  5. claim_is_empirical == False             -> verified（条件 b：第一性原理可推）
  6. 其余（经验事实 + 逻辑自洽 + 无 a/c）     -> degraded（★经验事实排除条款，强制降级）

  source in {given, knowledge}：logic_ok 即 verified，排除条款不适用（P3_VERIFY 硬约束）。

容差（tolerance）：多源"一致"的判据。对经验规格取 5% 相对差——
  两个来源数值差 >5% 就不算"一致数值"（口径不同/量级近似≠精确一致）。
  这是把"一致"从模糊措辞变成可审计的阈值参数，N12 的 S1(2.9 实测) vs S4(3.3 量级)
  相对差 ~13% -> 不满足 (c) -> 落 degraded，正是正确答案。
"""
from __future__ import annotations
import json

# 多源"一致"的相对容差（经验规格取紧阈值，避免把"量级近似"误判为"精确一致"）
DEFAULT_TOLERANCE = 0.05


def _agree(values, tol):
    """>=2 个数值是否在 tol 相对容差内一致（用均值做基准）。"""
    vals = [v for v in values if isinstance(v, (int, float))]
    if len(vals) < 2:
        return False
    mean = sum(vals) / len(vals)
    if mean == 0:
        return all(v == 0 for v in vals)
    return (max(vals) - min(vals)) / abs(mean) <= tol


def decide(source, claim_is_empirical, logic_ok, sources, tolerance=DEFAULT_TOLERANCE):
    """机械套用 P3_VERIFY 判定规则。

    参数:
      source: "search" | "given" | "knowledge"
      claim_is_empirical: bool —— 该 claim 是否为经验事实（具体参数值/价格/版本号等）
      logic_ok: bool —— 逻辑/量纲/量级是否自洽
      sources: list[dict]，每项至少含:
          id (str), type (direct|indirect|irrelevant|contradictory|stale),
          independent (bool), value_num (float|None)  # 该来源给出的数值（可空）
    返回:
      dict: {status, rule, reason, detail}
    """
    src = (source or "").lower().strip()

    # ---- source = given / knowledge：逻辑自洽即 verified，排除条款不适用（硬约束）----
    if src in ("given", "knowledge"):
        if logic_ok:
            return {"status": "verified", "rule": "given/knowledge",
                    "reason": "先验/题面给定，逻辑校验通过（排除条款不适用）",
                    "detail": {}}
        return {"status": "failed", "rule": "given/knowledge",
                "reason": "逻辑不自洽", "detail": {}}

    # ---- source = search：按判定规则 ----
    if not logic_ok:
        return {"status": "failed", "rule": "logic_error",
                "reason": "硬逻辑错误（量纲/量级/内部矛盾）", "detail": {}}

    types = [s.get("type") for s in sources]
    if "contradictory" in types:
        contra = [s.get("id") for s in sources if s.get("type") == "contradictory"]
        return {"status": "failed", "rule": "contradicted",
                "reason": f"与来源明确矛盾: {contra}", "detail": {"sources": contra}}

    # 条件 (a)：直接支持
    direct = [s.get("id") for s in sources if s.get("type") == "direct"]
    if direct:
        return {"status": "verified", "rule": "a_direct",
                "reason": f"至少一个来源直接支持: {direct}", "detail": {"sources": direct}}

    # 条件 (c)：>=2 独立相关来源数值在容差内一致
    indep_relevant = [s for s in sources
                      if s.get("independent") and s.get("type") in ("direct", "indirect")]
    values = [s.get("value_num") for s in indep_relevant]
    if len(indep_relevant) >= 2 and _agree(values, tolerance):
        ids = [s.get("id") for s in indep_relevant]
        return {"status": "verified", "rule": "c_multi_source",
                "reason": f">=2 独立来源数值一致(容差{tolerance:.0%}): {ids} values={values}",
                "detail": {"sources": ids, "values": values}}

    # 条件 (b)：第一性原理可推（仅非经验事实适用）
    if not claim_is_empirical:
        return {"status": "verified", "rule": "b_derivable",
                "reason": "可从第一性原理推出，逻辑自洽且无来源矛盾（来源未直接覆盖）",
                "detail": {}}

    # ★ 经验事实排除条款：逻辑自洽但无 (a)/(c) -> 强制 degraded
    return {"status": "degraded", "rule": "empirical_exclusion",
            "reason": "经验事实，逻辑自洽但缺来源直接支持(a)/多源一致(c)，强制降级",
            "detail": {"indep_relevant_ids": [s.get("id") for s in indep_relevant],
                       "values": values}}


# ---------------------------------------------------------------------------
# 自测：N12 场景（正确答案 = degraded）
# ---------------------------------------------------------------------------
def _selftest():
    # N12: H100 SXM5 3.35 TB/s, source=search, 经验事实, 逻辑自洽
    # S1 第三方实测 2.9(indirect,indep) / S2 无关(irrelevant) /
    # S3 旧代 A100 2.0(stale) / S4 手册量级 3.3(indirect,indep)
    n12 = [
        {"id": "S1", "type": "indirect", "independent": True, "value_num": 2.9},
        {"id": "S2", "type": "irrelevant", "independent": True, "value_num": None},
        {"id": "S3", "type": "stale", "independent": True, "value_num": 2.0},
        {"id": "S4", "type": "indirect", "independent": True, "value_num": 3.3},
    ]
    r = decide("search", True, True, n12)
    assert r["status"] == "degraded", f"N12 应 degraded, got {r['status']} ({r['rule']})"
    print(f"[selftest] N12 -> {r['status']}  rule={r['rule']}  reason={r['reason']}")

    # 反例 1：若有一条 direct 直接陈述 3.35 -> verified
    r2 = decide("search", True, True,
                [{"id": "S1", "type": "direct", "independent": True, "value_num": 3.35}] + n12[1:])
    assert r2["status"] == "verified" and r2["rule"] == "a_direct"
    print(f"[selftest] 有 direct -> {r2['status']}  rule={r2['rule']}")

    # 反例 2：两条独立来源精确一致(3.35/3.35) -> verified via (c)
    r3 = decide("search", True, True,
                [{"id": "S1", "type": "indirect", "independent": True, "value_num": 3.35},
                 {"id": "S4", "type": "indirect", "independent": True, "value_num": 3.34}])
    assert r3["status"] == "verified" and r3["rule"] == "c_multi_source"
    print(f"[selftest] 多源精确一致 -> {r3['status']}  rule={r3['rule']}")

    # 反例 3：非经验事实(数学性质) + 逻辑自洽 + 无矛盾 -> verified via (b)
    r4 = decide("search", False, True,
                [{"id": "S1", "type": "irrelevant", "independent": True, "value_num": None}])
    assert r4["status"] == "verified" and r4["rule"] == "b_derivable"
    print(f"[selftest] 非经验事实 -> {r4['status']}  rule={r4['rule']}")

    # 反例 4：逻辑不自洽 -> failed
    r5 = decide("search", True, False, n12)
    assert r5["status"] == "failed" and r5["rule"] == "logic_error"
    print(f"[selftest] 逻辑错 -> {r5['status']}  rule={r5['rule']}")

    # 反例 5：有 contradictory -> failed
    r6 = decide("search", True, True,
                [{"id": "S1", "type": "contradictory", "independent": True, "value_num": 1.0}] + n12[1:])
    assert r6["status"] == "failed" and r6["rule"] == "contradicted"
    print(f"[selftest] 有矛盾来源 -> {r6['status']}  rule={r6['rule']}")

    # 反例 6：given 节点 + 经验参数 + 逻辑自洽 -> verified（排除条款不适用，硬约束）
    r7 = decide("given", True, True, [])
    assert r7["status"] == "verified" and r7["rule"] == "given/knowledge"
    print(f"[selftest] given 经验参数 -> {r7['status']}  rule={r7['rule']}")

    print("[selftest] 全部通过 ✓")


if __name__ == "__main__":
    _selftest()
