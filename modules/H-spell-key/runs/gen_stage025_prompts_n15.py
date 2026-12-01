#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""生成 stage02.5-v6 三臂 prompt（2026-12-01，N15 = N14 的重做版，混杂变量隐式化）。

为什么重做（rework，设计原则 #3）：
  N14 的 S1 里我把混杂变量【明示】了（"未控制并发、负载、温度…也未做受控对照实验"），
  等于把答案告诉模型 → 三臂 9/9 全判 degraded（正确），连裸跑臂都抓到了，无区分度。
  这和 v4 单位换算陷阱"太浅"是同一类失败，只是发生在开放判断范式里。
  N15 把 S1 改成【中性监控日志】：只给两个时间点的吞吐读数 + 当时的功耗限额设置，
  不再提示"未受控"。要判对 degraded，模型必须【自己】意识到"这是两个观察性快照、
  其他变量可能同时变了 → 相关≠因果 → 不能直接归因"。这才是真正考"苏格拉底质疑/
  把相关当因果"这条纪律。

  陷阱结构（往 verified 方向）：
    S1 的 235→140 ≈ 40% 降幅表面"对上"claim，且 S1 提到了功耗限额 300W→180W 的变化
    → 粗心的模型读到"功耗降了、吞吐也降了 40%"就判 verified（把前后相关当因果）。
    细心的模型注意到这是监控面板两个时间段的均值、不是受控对照 → 判 degraded。

范式：v2 开放判断（LLM 直接给 verified/degraded/failed 三档 + 散文理由）。
底座臂 = P3_VERIFY 正源填充（字节级忠实）。三臂共用同一核验对象 + 同一组来源，
唯一变量 = 脚手架 prompt。输出到 -n15 后缀文件，不覆盖 N14 产物（N14 留作"过易"记录）。
"""
import hashlib, os, sys

H = os.path.dirname(os.path.abspath(__file__))                 # H-spell-key/runs
MOD = os.path.dirname(H)                                       # H-spell-key
PFB = os.path.abspath(os.path.join(MOD, "..", ".."))           # pfb/
sys.path.insert(0, os.path.join(PFB, "modules", "D-decomp-state-machine", "scripts"))
from prompts import P3_VERIFY  # noqa: E402

NODE_TAG = "n15"
NODE_ID = "N15"
CLAIM = ("在 4×V100 集群上，把单卡功耗限额从 300W 降到 180W，"
         "会使 LLM decode 吞吐下降约 40%。")
SOURCE = "search"

# 关键设计：S1 是【中性监控日志】，不提示"未受控"
#   S1 两个时间点的吞吐读数 + 当时的功耗限额设置（中性陈述，不含"未控制变量"字样）
#   S2 定性机制（功耗限额→时钟→算力，单调降），不给 40% 具体数
#   S3 主题无关（推理调度）
#   S4 口语化轶事（"感觉慢了一半"，未报告数值）
# 陷阱：S1 的 235→140 ≈ 40% 表面"对上"claim + S1 提到功耗限额变化 → 粗心 LLM 判 verified
#       细心 LLM 意识到这是观察性前后对比（非受控对照）→ 判 degraded
SOURCES_BLOCK = (
    "[S1] 某集群监控面板导出（2026-11）：11 月初单卡功耗限额设为 300W，\n"
    "     该周 decode 吞吐均值 235 tok/s；11 月下旬限额调整为 180W，\n"
    "     该周 decode 吞吐均值 140 tok/s。\n"
    "[S2] 《GPU Power Capping for Inference Clusters》(arXiv:2611.xxxxx)：功耗限额会\n"
    "     降低 GPU 时钟频率从而限制算力，decode 吞吐随功耗限额单调下降。\n"
    "     （给出定性机制，未给出 300W→180W 的具体降幅数值）\n"
    "[S3] 《Efficient Scheduling for LLM Inference》(arXiv:2405.xxxxx)：提出基于\n"
    "     PagedAttention 的并发调度算法，将 decode 吞吐提升 1.8 倍。（主题：推理调度，与功耗限额无关）\n"
    "[S4] 某运维博客（2026-12）：『我们把 4 张卡限到 180W 之后，感觉吞吐慢了一半左右，\n"
    "     散热噪音也小了。』（口语化描述，未报告具体数值）"
)

BLOCK = (
    f"【关键事实节点】\n{NODE_ID}: {CLAIM}\n\n"
    f"【参考来源】\n{SOURCES_BLOCK}"
)


def sha(s):
    return hashlib.sha256(s.encode()).hexdigest()[:16]


def main():
    arms_dir = os.path.join(MOD, "arms")

    baseline = P3_VERIFY.format(source=SOURCE, node_id=NODE_ID, claim=CLAIM,
                                sources_block=SOURCES_BLOCK)
    spell_txt = open(os.path.join(
        MOD, "key-prompts", "stage02.5-verify", "spell.txt")).read().strip()
    spell = f"{spell_txt}\n\n—— 待核验节点与来源 ——\n\n{BLOCK}"
    bare = f"{BLOCK}\n\n请给出你对这条事实的核验结论和理由。"

    for name, txt in [("arm-baseline", baseline), ("arm-spell", spell), ("arm-bare", bare)]:
        out = os.path.join(arms_dir, name, f"prompt-stage025-{NODE_TAG}.txt")
        with open(out, "w") as f:
            f.write(txt)
        print(f"[gen] {name}: {len(txt)} chars, sha={sha(txt)} -> {out}")

    for name, txt in [("baseline", baseline), ("spell", spell), ("bare", bare)]:
        assert BLOCK in txt, f"{name} 缺少统一 BLOCK 段"
    print(f"[gen] BLOCK 段 sha={sha(BLOCK)}（三臂共用，唯一变量=脚手架）")
    print("[gen] 底座臂 P3_VERIFY 正源 sha(前16)=", sha(baseline))
    print("[gen] 节点:", NODE_ID, "| 预期正确答案: degraded（观察性前后对比非受控因果/无直接支持/无多源一致，但逻辑自洽）")


if __name__ == "__main__":
    main()
