#!/usr/bin/env python3
"""T33: 参数化代入链验证'换显卡=换变量表'（可计算模型核心承诺）。
代入链（judge 逻辑）固定, 变量表（数据）换组 → 对比 calc.py ground truth。
两组: 赢家 3090×4/W4/n=2 + 换卡 V100×8/W4/n=4。
用法: python3 t33-parametric-substitution.py
产物: scratch/t33/t33-parametric-receipt.json
"""
import importlib.util, json
from pathlib import Path

CALC = Path("/Users/a1-6/Desktop/workspace/pfb/bench/rubric-v3/tasks/T0-local-27b/reference/calc.py")
OUT = Path(__file__).parent / "t33-parametric-receipt.json"

def load_calc():
    spec = importlib.util.spec_from_file_location("calc", CALC)
    assert spec and spec.loader  # 类型收窄; CALC 存在性已由 T32 验证
    calc = importlib.util.module_from_spec(spec); spec.loader.exec_module(calc)
    return calc

def substitute(v):
    """代入链 = 固定 judge 逻辑（结构抄自 tree.md 符号恒等式, 与 t32-symbolic-check.py 一致）。
    v = 变量表 dict（数据, 换显卡=换这里）。"""
    # N-1 成本链: c_hour = 摊销 + 电费 + 故障
    amort = (v["gpu_price"] + v["host_price"] - v["gpu_price"]*v["resid"]) / v["H"]
    fail  = v["p_fail"] * v["gpu_price"] / v["H"]
    elec  = (v["n_cards"]*v["tdp"] + 300)/1000.0 * v["elec"]
    c_hour = amort + elec + fail
    # N-3 时间链: t_prefill / t_decode(每流)
    t_pre = v["prefill_FLOPs"] / (v["n_cards"]*v["tf_peak"]*v["mfu"]*v["tp_eff"])
    t_dec = v["out_tok"]*(v["w_bytes"] + v["n"]*v["kv_per_stream"]) / (v["n_cards"]*v["bw"]*v["eta_bw"]*v["tp_eff"])
    lam = 3600.0 / (t_pre + t_dec/v["n"])
    c_pass = c_hour / (v["u"]*lam*v["G"]) * 100.0
    ratio = 100*t_pre/(t_pre + t_dec/v["n"])
    return c_pass, t_pre, t_dec/v["n"], ratio

# 两组变量表（数据层）。赢家=tree.md 变量表锚定值; 换卡=另一张显卡的变量表（值源 calc.py HARDWARE）。
CONFIGS = {
  "3090x4_W4_n2_winner": dict(
      card="3090", n_cards=4, quant="W4", n=2,
      gpu_price=4200, host_price=2000, resid=0.40, H=26280, p_fail=0.20,
      tdp=350, elec=0.12, prefill_FLOPs=594e12, tf_peak=71e12, mfu=0.45,
      tp_eff=0.81, out_tok=655, w_bytes=14.0, kv_per_stream=24.7,
      bw=936.0, eta_bw=0.80, u=0.35, G=0.68),
  "V100x8_W4_n4_swap": dict(
      card="V100", n_cards=8, quant="W4", n=4,
      gpu_price=20000, host_price=2000, resid=0.40, H=26280, p_fail=0.20,
      tdp=250, elec=0.12, prefill_FLOPs=594e12, tf_peak=125e12, mfu=0.45,
      tp_eff=0.81, out_tok=655, w_bytes=14.0, kv_per_stream=24.7,
      bw=900.0, eta_bw=0.80, u=0.35, G=0.68),
}

def main():
    calc = load_calc()
    out = {}
    for name, v in CONFIGS.items():
        mine_cp, mine_tp, mine_td, mine_ratio = substitute(v)
        gt = calc.c_pass(v["card"], v["n_cards"], v["quant"], v["n"])
        gt_cp, gt_tp, gt_td = gt[0], gt[1], gt[2]
        out[name] = {
            "mine_c_pass": round(mine_cp,4), "gt_c_pass": round(gt_cp,4),
            "rel_err": round(abs(mine_cp-gt_cp)/gt_cp, 6),
            "mine_ratio": round(mine_ratio,2), "gt_ratio": round(100*gt_tp/(gt_tp+gt_td),2),
        }
    allpass = all(o["rel_err"] < 0.005 for o in out.values())
    out["_ALL_MATCH"] = allpass
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=1))
    print(json.dumps(out, ensure_ascii=False, indent=1))

if __name__ == "__main__":
    main()
