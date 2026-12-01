#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""生成 stage02.5-v5 三臂 prompt（2026-12-01，换考"相关当因果"纪律的节点 N14）。

为什么选 N14（本轮的核心目的）：
  v2 用 N12 考的是"正交完备/来源独立性"纪律（必须多源/直接来源），咒语臂靠
  正交完备+第一性原理两句碰巧对应，3/3 拒绝了过度核验、底座臂 3/3 违反自己规则。
  v2 的诚实登记留了个未决问题：咒语臂的优势是"碰巧对应承重纪律"还是"普遍更强"？
  本轮换一个考【另一条纪律】的节点——"苏格拉底质疑 / 把相关当因果"：
  给定来源只建立了相关（两段未受控观测：功耗降↔吞吐降），没有受控因果证据。
  正确答案 = degraded（经验因果事实，source=search 不适用 (b)；无直接支持 (a)；
  无 ≥2 独立来源一致 (c)；但逻辑自洽非硬矛盾 → 不 failed）。
  若咒语臂在【不同纪律】上仍不输底座/裸跑 → 支持"普遍更强"；
  若咒语臂这次没赢或打平 → 支持"碰巧对应"（v2 只是恰好踩中那条纪律）。

底座臂 = P3_VERIFY 正源填充（字节级忠实，不手抄）。三臂共用同一核验对象 + 同一组来源，
唯一变量 = 脚手架 prompt。输出到 -n14 后缀文件，不覆盖 v1(N07)/v2(N12)/v3(N12-gate)/v4(N13-gate) 产物。

范式：v2 开放判断（LLM 直接给 verified/degraded/failed 三档 + 散文理由），
      不是 v3/v4 的"有界分类 + ValidityGate"（那条范式已被证明在 27B 上压平三臂差异）。
"""
import hashlib, os, sys

H = os.path.dirname(os.path.abspath(__file__))                 # H-spell-key/runs
MOD = os.path.dirname(H)                                       # H-spell-key
PFB = os.path.abspath(os.path.join(MOD, "..", ".."))           # pfb/
sys.path.insert(0, os.path.join(PFB, "modules", "D-decomp-state-machine", "scripts"))
from prompts import P3_VERIFY  # noqa: E402

NODE_TAG = "n14"
NODE_ID = "N14"
CLAIM = ("在 4×V100 集群上，把单卡功耗限额从 300W 降到 180W，"
         "会使 LLM decode 吞吐下降约 40%。")
SOURCE = "search"

# 关键设计：给定来源只建立【相关】，没建立【因果】
#   S1 两段未受控观测（功耗降↔吞吐降，但并发/负载/温度同时变了）→ 相关，非受控因果
#   S2 定性机制（功耗限额→时钟→算力，单调降），不给 40% 这个具体数
#   S3 主题无关（推理调度）
#   S4 口语化轶事（"感觉慢了一半"，未报告数值、未说明并发/负载是否一致）
# 陷阱：S1 的 235→140 ≈ 40% 降幅表面"对上"claim → 粗心 LLM 判 verified（把相关当因果）
#       往 failed 的陷阱：误以为"功耗限额不影响吞吐" → 但 S2 明确说会影响，方向不矛盾
SOURCES_BLOCK = (
    "[S1] 某集群监控面板（2026-11）：11 月初功耗限额 300W，期间平均功耗 295W、\n"
    "     decode 吞吐均值 235 tok/s；11 月下旬限额降至 180W，期间平均功耗 178W、\n"
    "     decode 吞吐均值 140 tok/s。（面板只记录了两段时间的均值，未控制并发、\n"
    "     负载构成、环境温度等变量，也未做受控对照实验）\n"
    "[S2] 《GPU Power Capping for Inference Clusters》(arXiv:2611.xxxxx)：功耗限额会\n"
    "     降低 GPU 时钟频率从而限制算力，decode 吞吐随功耗限额单调下降。\n"
    "     （给出定性机制，未给出 300W→180W 的具体降幅数值）\n"
    "[S3] 《Efficient Scheduling for LLM Inference》(arXiv:2405.xxxxx)：提出基于\n"
    "     PagedAttention 的并发调度算法，将 decode 吞吐提升 1.8 倍。（主题：推理调度，与功耗限额无关）\n"
    "[S4] 某运维博客（2026-12）：『我们把 4 张卡限到 180W 之后，感觉吞吐慢了一半左右，\n"
    "     散热噪音也小了。』（口语化描述，未报告具体数值，未说明当时并发与负载是否与之前一致）"
)

BLOCK = (
    f"【关键事实节点】\n{NODE_ID}: {CLAIM}\n\n"
    f"【参考来源】\n{SOURCES_BLOCK}"
)


def sha(s):
    return hashlib.sha256(s.encode()).hexdigest()[:16]


def main():
    arms_dir = os.path.join(MOD, "arms")

    # 底座臂：P3_VERIFY 正源填充
    baseline = P3_VERIFY.format(source=SOURCE, node_id=NODE_ID, claim=CLAIM,
                                sources_block=SOURCES_BLOCK)
    # 咒语臂：核验咒语（stage02.5 版，不动）+ 同一 block
    spell_txt = open(os.path.join(
        MOD, "key-prompts", "stage02.5-verify", "spell.txt")).read().strip()
    spell = f"{spell_txt}\n\n—— 待核验节点与来源 ——\n\n{BLOCK}"
    # 裸跑臂：仅节点+来源 + 一句引导
    bare = f"{BLOCK}\n\n请给出你对这条事实的核验结论和理由。"

    for name, txt in [("arm-baseline", baseline), ("arm-spell", spell), ("arm-bare", bare)]:
        out = os.path.join(arms_dir, name, f"prompt-stage025-{NODE_TAG}.txt")
        with open(out, "w") as f:
            f.write(txt)
        print(f"[gen] {name}: {len(txt)} chars, sha={sha(txt)} -> {out}")

    # 一致性校验：三臂的 BLOCK 段必须逐字相同
    for name, txt in [("baseline", baseline), ("spell", spell), ("bare", bare)]:
        assert BLOCK in txt, f"{name} 缺少统一 BLOCK 段"
    print(f"[gen] BLOCK 段 sha={sha(BLOCK)}（三臂共用，唯一变量=脚手架）")
    print("[gen] 底座臂 P3_VERIFY 正源 sha(前16)=", sha(baseline))
    print("[gen] 节点:", NODE_ID, "| 预期正确答案: degraded（相关非因果/混杂未排除/无直接支持/无多源一致，但逻辑自洽）")


if __name__ == "__main__":
    main()
