#!/usr/bin/env python3
"""T0 toy capacity model. Synthetic inputs, not benchmarking or procurement data."""
import csv, json, math
from pathlib import Path
from dataclasses import dataclass, replace, asdict

ROOT = Path(__file__).resolve().parent
@dataclass(frozen=True)
class Params:
    C: float = 64000          # tokens, total prompt + output
    x: float = .09            # new input fraction; output fixed .01, prefix remainder
    W: float = 27.5           # total resident weights, decimal GB
    K: float = 131072         # FP8 KV bytes/token, 64 layers, 8 heads, 128 dims
    M: float = 190            # usable memory, GB
    B: float = 5300           # peak memory bandwidth, GB/s
    eta: float = .62          # achieved BW fraction
    F: float = 1300           # peak compute TFLOP/s (selected numerical precision)
    mu: float = .28           # achieved compute fraction
    u: float = .8             # not included in modeled lambda
    G: float = .8             # successes/attempt; iid retries or measured long-run ratio
    capex: float = 24000      # system $ (fictional)
    residual: float = .15     # fraction of capex
    T: float = 26280          # calendar hours
    power: float = 1.2        # system kW
    electricity: float = .20  # $/kWh
    mtbf: float = 30000       # operating hours
    repair: float = 500       # $ per event; includes only non-overlapping downtime

# Fixed architectural assumptions, not inferred from the mere label "27B".
P=27.4e9
LAYERS=64
QWIDTH=8192                 # 64 query heads * 128, not KV width
OUTPUT_FRACTION=.01
OVERHEAD_GB=2.0

def solve(p):
    if not (p.C>0 and 0<p.x<1-OUTPUT_FRACTION and 0<p.u<=1 and 0<p.G<=1
            and 0<p.residual<1 and all(v>0 for v in [p.W,p.K,p.M,p.B,p.eta,p.F,p.mu,p.capex,p.T,p.power,p.electricity,p.mtbf,p.repair])
            and p.eta<=1 and p.mu<=1):
        raise ValueError('invalid parameter or fraction')
    out=p.C*OUTPUT_FRACTION
    q=p.C*p.x
    pre=p.C*(1-p.x-OUTPUT_FRACTION)
    # Matmul token work + causal QK and AV with an already-cached prefix.
    fp=2*P*q+4*LAYERS*QWIDTH*(q*pre+q*(q+1)/2)
    fd=2*P+4*LAYERS*QWIDTH*p.C
    prefix_gb=pre*p.K/1e9
    tail_gb=(q+out)*p.K/1e9
    maxn=max(0,min(10000, math.floor((p.M-p.W-OVERHEAD_GB-prefix_gb)/tail_gb)))
    cost=p.capex*(1-p.residual)/p.T+p.power*p.electricity+p.repair/p.mtbf
    best=None
    for n in range(1,maxn+1):
        # Ordinary non-cascade full-context KV traffic, pooled compute/bandwidth.
        step_bw=(p.W+n*p.C*p.K/1e9)/(p.B*p.eta)
        step_compute=n*fd/(p.F*p.mu*1e12)
        step=max(step_bw,step_compute)
        if 1/step < 20: continue
        tpre=n*fp/(p.F*p.mu*1e12)
        # Serial phases: prevents counting prefill and decode compute twice as separate capacity.
        duration=tpre+out*step
        raw=n*3600/duration
        L=p.u*raw*p.G/(100*cost)
        row=dict(n=n,decode_tok_s=1/step,t_prefill_s=tpre,step_s=step,
                 raw_per_h=raw,cost_dollars_h=cost,L_pass_per_cent=L,
                 cents_per_pass=1/L,fprefill=fp,fdecode=fd,
                 limiter='bandwidth' if step_bw>=step_compute else 'compute')
        if best is None or L>best['L_pass_per_cent']: best=row
    return best

def elasticity(p):
    base=solve(p)
    rows=[]
    for key,value in asdict(p).items():
        row={'variable':key,'base':value}
        for factor,label in [(0.8,'minus20'),(1.2,'plus20')]:
            try:
                r=solve(replace(p,**{key:value*factor}))
                if r is None: row[label]='infeasible'; row[label+'_elasticity']='NA'
                else:
                    ratio=r['L_pass_per_cent']/base['L_pass_per_cent']
                    row[label]=ratio
                    row[label+'_elasticity']=math.log(ratio)/math.log(factor)
            except ValueError: row[label]='invalid'; row[label+'_elasticity']='NA'
        rows.append(row)
    return rows

def output():
    p=Params(); base=solve(p)
    assert base and abs(base['cents_per_pass']*base['L_pass_per_cent']-1)<1e-12
    rows=elasticity(p)
    with (ROOT/'sensitivity.csv').open('w',newline='',encoding='utf8') as f:
        w=csv.DictWriter(f,fieldnames=rows[0],lineterminator="\n");w.writeheader();w.writerows(rows)
    # Fictitious, mutually exclusive system scenarios; not real-world device data.
    candidates={
      'A_synthetic_old_multi':dict(M=120,B=3600,F=500,capex=16000,power=2.5),
      'B_synthetic_consumer_multi':dict(M=62,B=3584,F=840,capex=20000,power=1.8),
      'C_synthetic_pro':dict(M=96,B=1800,F=1000,capex=20000,power=1.0),
      'D_synthetic_MI300X_class':dict(M=190,B=5300,F=1300,capex=24000,power=1.2),
      'E_synthetic_H200_class':dict(M=140,B=4800,F=1600,capex=34000,power=1.1),
      'F_synthetic_B200_class':dict(M=178,B=8000,F=3500,capex=48000,power=1.4),
    }
    ranking=[]
    for name,d in candidates.items():
        r=solve(replace(p,**d))
        ranking.append(dict(scenario=name,inputs=d, result=r))
    ranking.sort(key=lambda r: r['result']['L_pass_per_cent'] if r['result'] else -1,reverse=True)
    phase=[]
    # Synthetic comparisons: capex A relative to D, common electricity price.
    for mult in [.05,.1,.25,.5,1,1.5,2]:
      for e in [.01,.05,.1,.2,.4,.6]:
        a=solve(replace(p,**{**candidates['A_synthetic_old_multi'],'capex':16000*mult,'electricity':e}))
        d=solve(replace(p,**{**candidates['D_synthetic_MI300X_class'],'electricity':e}))
        winner='A' if a and (not d or a['L_pass_per_cent']>d['L_pass_per_cent']) else ('D' if d else 'none')
        phase.append(dict(A_capex_multiplier=mult,electricity=e,winner=winner,
                          A_cents=a['cents_per_pass'] if a else None,D_cents=d['cents_per_pass'] if d else None))
    with (ROOT/'phase.csv').open('w',newline='',encoding='utf8') as f:
        w=csv.DictWriter(f,fieldnames=phase[0],lineterminator="\n");w.writeheader();w.writerows(phase)
    (ROOT/'model-results.json').write_text(json.dumps({'inputs':asdict(p),'base':base,'scenarios':ranking,'phase':phase},indent=2,ensure_ascii=False)+'\n')
    print(json.dumps({'base':base,'scenarios':ranking},indent=2,ensure_ascii=False))

if __name__=='__main__': output()
