# origin: ai
# idea53-theory 单元 · data（登记 module 级 research/ 原位文件，登记代替搬迁）
# 注意：脚本间互相 import（idea53_common.py 等），路径硬编码，**不要移动**。

## 脚本 + 数据（research/ 原位，成对登记）
| 文件 | 角色 |
|---|---|
| `idea53-theory.py` / `idea53-theory.json` | 主闭式：瓶颈因子树×每节点信息增益 |
| `idea53-theory-flip.py` / `-flip.json` / `-flip.md` | flip/time-shift 主结果（预注册锚 GOAL.md §0.5 @ eb1b0598c） |
| `idea53-theory-mi.py` / `-mi.json` | 形式互信息版（H(surface)−H(surface\|deep)，flip 版局限节的补救） |
| `idea53-theory-reorder.py` / `-reorder.json` | 重排序稳健性检查 |
| `idea53-additive-tree-perturbation.py` / `.json` | 基线扰动模型（树+对角角） |
| `idea53-nondiag-toy.py` / `.json` / `-results.md` | 泛化探针#1：弹性非对角 |
| `idea53-corrnoise-toy.py` / `.json` / `-results.md` | 泛化探针#2：扰动协方差非对角 |
| `idea53-resistor-model.py` / `.json` / `.md` | 电阻瓶颈模型（树状 2x2 分解） |
| `idea53-nonlinear-curvature-check.py` | 非线性曲率检查 |
| `idea53-cross-domain-replication.py` / `.json` | 跨域复制（结论未读头部，[待核验]） |
| `idea53-supply-bottleneck-enrichment.py` | 描述性富集（L4 富集三源 p<0.05，commit 0e866871c） |
| `idea53-supply-bottleneck-info-contribution.py` | 严格节点级 MI（commit faa636247，#53 claim 判死的一手来源） |
| `idea53-run-tree-bottleneck-enrichment.py` | run 树瓶颈富集 |
| `idea53-cross-gradient.py` / `.json` / `.md` | make-or-break 交叉梯度（三源 I(L;C)=0.0b） |
| `idea53-info-theoretic-contribution.py` / `.json` / `.md` / `-info-contribution-results.json` | 因果测量修正版（撤回初版"支持"判断） |
| `idea53-vfine-label.py` / `idea53-vfine-labels.json` | 细粒度标签 |
| `idea53_common.py` | 公共词表/工具（各脚本 import） |

## 经验数据源（三份 GPU run 树，原位不搬）
①rep-scan 15 树 3849 节点 / ②t53b 18 树 5497 节点 / ③stage-ablation GPU 域 26 树 18243 节点
（level 口径不同不可合并，同源自比——见 idea53-info-theoretic-contribution.md 数据节）。
