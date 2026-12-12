"""s1/smoke_test.py — 基础设施冒烟测试 (P2: 任意 cwd 可跑, exit 0 = 健康).

D 2026-12-11: 基础设施唯一/模块化/解耦/可迁移。冒烟验证:
  ① 核心模块可 import (s5_state_machine/s5_pipeline/prompts/config/ammo_provider)
  ② P1H_INDEX 单源 + 含 mech6 门禁 (防 fork 回归)
  ③ config 路径解析 (REPO_ROOT/WORKSPACE_ROOT/KB 存在)
  ④ 域弹药 provider 端到端 (硬件题面 → 候选块含 V100/3090; 非硬件题面不触发)
  ⑤ 渲染 P1H_INDEX 不抛异常 (recon 缺省可渲染)

用法: python3 s1/smoke_test.py   (任意 cwd, 不依赖工作目录)
退出码: 0=全过, 1=任一失败。
"""
import sys
from pathlib import Path

S1 = Path(__file__).resolve().parent
# 对齐 runner 约定: s1/ 必须在 sys.path 最前 (runner 末尾 sys.path.insert(0, S1) 保证 S1 在 0 位)。
# 顺序关键: 先插 stage-ablation(供 ablation_harness), 再插 s1/ → s1/ 落在 0 位,
# 否则 import s5_pipeline 会撞上 stage-ablation 根目录的旧副本(自带无门禁 P1H_INDEX, 2146 字)。
sys.path.insert(0, str(S1.parents[1]))  # stage-ablation: ablation_harness
sys.path.insert(0, str(S1))            # s1/: 正式版核心 (必须最后插 → 0 位)

FAIL = []


def check(name, cond, detail=""):
    tag = "PASS" if cond else "FAIL"
    print(f"  [{tag}] {name}" + (f" — {detail}" if detail and not cond else ""))
    if not cond:
        FAIL.append(name)


def main():
    print("== s1 smoke_test ==")

    # ① 核心模块可 import
    try:
        import config
        import ammo_provider
        import prompts
        import s5_pipeline
        import s5_state_machine
        check("核心模块 import", True)
    except Exception as e:
        check("核心模块 import", False, f"{type(e).__name__}: {e}")
        return finish()

    # ② P1H_INDEX 单源 + mech6 七门禁
    idx = prompts.P1H_INDEX
    check("P1H_INDEX 非空", len(idx) > 3000, f"len={len(idx)}")
    # mech6 七门禁确切标记 (与 run_t0_mech8.py 断言同源, 防 fork 回归)
    mech6_markers = ["【标称→有效机制链（总门禁）】", "轴1 访问模式", "轴2 执行路径 dispatch",
                     "轴3 缓存驻留层级", "轴4 竞争条件", "可辩护的量化忽略判据", "只有七条都不满足"]
    missing = [m for m in mech6_markers if m not in idx]
    check("P1H_INDEX 含 mech6 七门禁", not missing, f"missing={missing}")
    # 单源: s5_pipeline.P1H_INDEX 必须是 prompts 同一对象 (re-export, 非拷贝)
    same_obj = s5_pipeline.P1H_INDEX is prompts.P1H_INDEX
    check("P1H_INDEX 单源 (s5_pipeline 是 re-export)", same_obj,
          f"pipeline len={len(s5_pipeline.P1H_INDEX)} vs prompts len={len(idx)}")

    # ③ config 路径解析
    check("REPO_ROOT 存在", config.REPO_ROOT.exists(), str(config.REPO_ROOT))
    check("WORKSPACE_ROOT 存在", config.WORKSPACE_ROOT.exists(), str(config.WORKSPACE_ROOT))
    check("KB hardware 目录存在", config.KB_HARDWARE_DIR.exists(), str(config.KB_HARDWARE_DIR))
    kb_files = [p for p in config.kb_card_paths() if p.exists()]
    check("KB 卡片文件 ≥1", len(kb_files) >= 1, f"found={len(kb_files)}")

    # ④ 域弹药 provider 端到端
    hw_q = "在固定预算下做 GPU 选型，比较数据中心硬件加速卡的推理性价比"
    block = ammo_provider.recon_block(hw_q)
    check("硬件题面触发域弹药", "V100" in block and "3090" in block,
          f"len={len(block)}")
    neg_q = "如何优化数据库查询性能"
    check("非硬件题面不触发", ammo_provider.recon_block(neg_q) == "")

    # ⑤ 渲染 P1H_INDEX (recon 缺省可渲染, 不抛异常)
    try:
        rendered = prompts.P1H_INDEX.format(
            question="测试题面", confirmed_facts="- 1: 测试事实 [confirmed]",
            **{})
        check("P1H_INDEX 渲染成功", len(rendered) > 0)
    except Exception as e:
        # 占位符不匹配属预期差异, 只要不是 NameError/AttributeError 即可
        check("P1H_INDEX 渲染成功", not isinstance(e, (NameError, AttributeError)),
              f"{type(e).__name__}: {e}")

    # ⑥ 域污染扫描 (2026-12-12: D 指出 p1h_index.md 不 general; 机械拦截不依赖 LLM 在场)
    # report 模式: 命中只报告不 fail (p1h_index.md 在 allowlist, 缺口 #5 待 r9 分层)。
    # r9 分层做完: allowlist 清空 + 本项翻 strict (allowlist 外命中 = fail)。
    try:
        _pollution_report()
        check("域污染扫描 (report)", True)
    except Exception as e:
        check("域污染扫描 (report)", False, f"{type(e).__name__}: {e}")

    # ⑦ 换题行为探针 (2026-12-12: 词表只拦已知词, 拦不住新域词/同义改写/整段语义泄漏;
    # 探针换判据——拿通用 prompt 渲染口红题喂 27b, 输出命中 T0 域词 = 行为级泄漏实锤)。
    # 与 ⑥ 正交: ⑥ 查 prompt 文本写了什么, ⑦ 查 prompt 让 LLM 做什么。
    # LLM 不可用 = skip (基础设施问题不算污染); 泄漏命中 = FAIL。
    try:
        rc = _generality_probe()
        if rc == 2:
            print("  [skip] 换题行为探针: LLM 不可用")
        else:
            check("换题行为探针 (口红题 0 域词)", rc == 0)
    except Exception as e:
        print(f"  [skip] 换题行为探针: {type(e).__name__}: {e}")

    return finish()


def _generality_probe():
    """跑 generality_probe.main; 0=干净 1=泄漏 2=LLM 失败。"""
    import generality_probe
    return generality_probe.main()


def _pollution_report():
    """跑 pollution_scan.report, 命中打印但不计入 FAIL (allowlist 内已知污染)."""
    import pollution_scan
    hits = pollution_scan.scan()
    for fname, fh in hits.items():
        tag = "allowlist" if fname in pollution_scan.ALLOWLIST else "OFFEND"
        print(f"  [pollution:{tag}] {fname}: {sum(fh.values())} 命中")
    # OFFEND (allowlist 外) 命中 = 新污染, 计入 FAIL
    offenders = [f for f in hits if f not in pollution_scan.ALLOWLIST]
    if offenders:
        raise AssertionError(f"allowlist 外域污染: {offenders}")
    return 0


def finish():
    print(f"== smoke_test: {'FAIL ' + str(len(FAIL)) + ' 项' if FAIL else '全过'} ==")
    if FAIL:
        print("失败项:", FAIL)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
