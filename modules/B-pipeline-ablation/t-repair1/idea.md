# origin: ai
# 单元: t-repair1 — repair 环节有效性消融（Fix-A/Fix-B/Fix-AB）

## 命题
decomp 管线的 repair 环节（对 rework 节点的二次修复）有两类候选策略：Fix-A（value_mismatch 定向修复）/ Fix-B（angle mode 通用重审）。命题：至少一个策略能把节点级修复率显著抬高于 baseline。

## 可证伪预言
- P-B: Fix-B 后节点级修复率 > 3.7%（corpus 基线 0.037）。
- P-A: Fix-A 后 value_mismatch 修复率 > 2.4%（corpus 基线 0.024）。⚠️ Q6 域 value_mismatch 分母=0 → 主判别不可测，降级间接观察；正式测需 gpu 域补臂。
