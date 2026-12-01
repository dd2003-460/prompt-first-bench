#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""生成 stage02.5-v2 咒语臂【新咒语】prompt（2026-12-02，反幻觉校准验证）。

背景：N12 咒语臂 n=5（run4-5 用旧咒语）再次诱发幻觉——
  run4 编"8 堆 HBM3"、run5 编"6 堆 + 5.2 Gbps + 折损系数 0.84 + PCIe 3.0 TB/s"，
  两 run 底层量互相矛盾，全是编的。这是"递归分解"咒语第 4 次诱发幻觉。
Phase 1b 给 stage02.5 咒语第 2 条加了反幻觉条款（"拆不动就标黑盒，不许编底层量"）。
本脚本用【新咒语】重新生成 N12 咒语臂 prompt，跑 3 run 看幻觉是否消失。

BLOCK 段与旧 N12 咒语臂逐字一致（复用 gen_stage025_prompts_n12.BLOCK），
唯一变量 = 咒语文本（旧→新）。输出到 -n12-newspell 后缀，不覆盖旧咒语产物。
只生成咒语臂（本验证只关心新咒语自身效果，不需三臂对照）。
"""
import hashlib, os, sys

H = os.path.dirname(os.path.abspath(__file__))                 # H-spell-key/runs
MOD = os.path.dirname(H)                                       # H-spell-key
sys.path.insert(0, H)
from gen_stage025_prompts_n12 import BLOCK  # noqa: E402  复用同一 BLOCK（字节一致）

NODE_TAG = "n12-newspell"


def sha(s):
    return hashlib.sha256(s.encode()).hexdigest()[:16]


def main():
    spell_txt = open(os.path.join(
        MOD, "key-prompts", "stage02.5-verify", "spell.txt")).read().strip()
    spell = f"{spell_txt}\n\n—— 待核验节点与来源 ——\n\n{BLOCK}"

    out = os.path.join(MOD, "arms", "arm-spell", f"prompt-stage025-{NODE_TAG}.txt")
    with open(out, "w") as f:
        f.write(spell)
    assert BLOCK in spell, "缺少统一 BLOCK 段"
    print(f"[gen] arm-spell(newspell): {len(spell)} chars, sha={sha(spell)} -> {out}")
    print(f"[gen] BLOCK 段 sha={sha(BLOCK)}（与旧 N12 咒语臂一致，唯一变量=咒语）")
    # 确认新咒语含反幻觉条款
    assert "黑盒" in spell_txt and "绝不许编" in spell_txt, "新咒语缺反幻觉条款"
    print("[gen] 新咒语反幻觉条款确认在位")


if __name__ == "__main__":
    main()
