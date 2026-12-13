#!/usr/bin/env python3
"""Counterfactual scenarios; prices/performance NOT measured. CNY/fen throughout."""
import csv, json, math
from dataclasses import replace
from pathlib import Path
from model import Params,solve
ROOT=Path(__file__).resolve().parent
# GPU specifications are from manufacturers; all whole-system costs and efficiency assumptions are synthetic.
# A suffix K8 means a separately assumed FP8 KV; its backend and quality are not established.
# W4 is a hypothetical converted checkpoint, NOT an assertion D authorizes weight conversion.
DEVICES={
  'V100x4_PCIe_W4_K16': dict(M=62,B=3600,F=448,eta=.45,mu=.20,power=1.5,capex=10000,K=262144),
  'V100x4_PCIe_FP16_K16':dict(M=62,B=3600,F=448,eta=.45,mu=.20,power=1.5,capex=10000,K=262144,W=54.8),
  'RTX4090_W4_K8':dict(M=22,B=1008,F=165,eta=.62,mu=.28,power=.65,capex=20000,K=131072),
  'RTX3090_W4_K8':dict(M=22,B=936,F=142,eta=.62,mu=.28,power=.55,capex=11000,K=131072),
  'RX7900XTX_W4_K8':dict(M=22,B=960,F=123,eta=.55,mu=.23,power=.60,capex=12000,K=131072),
  'A100_80_PCIe_W4_K16':dict(M=76,B=1935,F=312,eta=.62,mu=.28,power=.65,capex=60000,K=262144),
  'MI300X_W4_K16':dict(M=185,B=5300,F=1300,eta=.62,mu=.28,power=1.2,capex=160000,K=262144),
  'H200_SXM_W4_K16':dict(M=136,B=4800,F=1979,eta=.62,mu=.28,power=1.2,capex=240000,K=262144),
}

def make_rows():
 p=Params(W=15.5,u=.98,G=.8,electricity=.8,residual=.1,repair=1200,mtbf=30000)
 rows=[]
 for S in (8000,32000,64000):
  for h in (.9,.95,.98):
   for name,kw in DEVICES.items():
    pp=replace(p,C=S,x=.99-h,**kw)
    r=solve(pp)
    row=dict(S=S,h=h,candidate=name,status='roofline only' if r else 'infeasible under assumptions',n='',decode_s='',phase='',prefill_share='',fen_per_pass='')
    if r:
     pf=r['t_prefill_s'];dec=S*.01*r['step_s'];share=pf/(pf+dec)
     row.update(n=r['n'],decode_s=round(r['decode_tok_s'],3),phase='P' if pf>dec else 'D',
                prefill_share=round(share,4),fen_per_pass=round(r['cents_per_pass'],5))
    rows.append(row)
 return rows

def main():
 rows=make_rows()
 with (ROOT/'hardware-scenarios.csv').open('w',encoding='utf8',newline='') as f:
  writer=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');writer.writeheader();writer.writerows(rows)
 for S in (8000,32000,64000):
  for h in (.9,.95,.98):
   pool=[r for r in rows if r['S']==S and r['h']==h and r['fen_per_pass']!='']
   if pool:
    b=min(pool,key=lambda r:r['fen_per_pass'])
    print(S,h,b['candidate'],b['phase'],b['fen_per_pass'])
if __name__=='__main__': main()
