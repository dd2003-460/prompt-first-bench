#!/usr/bin/env python3
"""Reproduce Lead v2's simplified roofline algebra without importing its numpy code.
This independently checks the published baseline, not hardware performance.
"""
import math
N=27e9; D=4096; S=65536; BW=1009e9*.85; F=82e12*.4; WEIGHT=N*.5
B_NOM=8; C=.1095; G=.8; U=.98

def grid(batch, h):
    workload=10*(1-h)*(2*N+4*D*S)
    # Match Lead's 10,001-point alpha grid and its equal-roof criterion.
    a=min((k/10000 for k in range(10001)),key=lambda a:abs((1-a)*BW/WEIGHT*batch-a*F/workload))
    return a,min((1-a)*BW/WEIGHT*batch,a*F/workload)

def main():
    bmax=int((24e9-N*.5-2e9)/(2*60*128*8*S))
    a,p=grid(B_NOM,.9)
    scaled=p*min(B_NOM,max(bmax,1))/B_NOM
    a1,p1=grid(1,.9)
    d=.001
    # Lead perturbs h multiplicatively, evaluates the nominal-batch alpha, then scales.
    up=grid(B_NOM,.9*(1+d))[1];dn=grid(B_NOM,.9*(1-d))[1]
    e=(math.log(up)-math.log(dn))/(2*d)
    converted=U*G*scaled*3600/(S*.01)/(100*C)
    print(f'Bmax={bmax}, alpha_B8={a:.4f}, postscaled={scaled:.4f} output/s')
    print(f'alpha_B1={a1:.4f}, recomputed_B1={p1:.4f} output/s')
    print(f'Lead-formula local h elasticity ≈{e:.3f}')
    print(f'unit conversion example u={U}, G={G}, O={S*.01}: L≈{converted:.4f} pass/cent')
if __name__=='__main__':main()
