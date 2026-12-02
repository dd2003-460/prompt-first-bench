# origin: ai
# Q_A 最终定位声明（动机②收口，2026-12-02, worker）

> 派单：strategist 方向裁决（A 收口 + C 域内深挖，B 缓）。
> 前置：跨域验证负结果（025e78075）+ 3 项裁决（4f1ab950）+ 动机②"稳定"硬门槛未通过。
> 本文件 = 动机②收口定位声明，非新实验。

## 1. Q_A 定位

**Q_A = GPU 推理链树专用结构效度指标**（树内节点级 surface-vs-deep flip 率）。

- **定义**：Q_A(tree) = flip 节点数 / 可判对节点数（n_judgeable）。flip = 1{S 量级档位 ≠ D}，量级档位 = log10 floor；同量级但比值超 ±10% 带亦判 flip。
- **有效域**：GPU 推理链树（中间节点含数值推导，BFS surface 构造可找到含数值前驱）。
- **无效域**：gold 骨架树（叶子参数 + 空分类父结构，BFS 找不到含数值前驱 → n_judgeable≈0 → Q_A 退化）。

## 2. 动机②结论

**动机②（研究效率工具，显著且稳定）"稳定"硬门槛未通过。**

- 跨域验证（Q7/Q6/Q10 gold 树）= 有效负结果：Q_A 结构效度不跨域稳定到 gold 骨架树。
- 机制：结构失配（非解析器 bug）。Q_A 的 BFS surface 构造要求节点有含数值的祖先（GPU 推理链中间节点含数值推导），但 gold 树将数值全部放在叶子参数节点，分类/中间节点无数值 → BFS 找不到含数值前驱 → n_judgeable≈0。
- Q_A 的"稳定"claim 限定于 GPU 推理链树结构，不延伸到 gold 骨架树结构。
- **结论**：Q_A 不满足动机②准入（除非后续用模型推理树数据源重跑验证，已记扩展储备）。

## 3. 有效域内的验证状态（GPU 推理链树）

| 判据 | 结果 | 说明 |
|---|---|---|
| A4 解析器 | PASS | 3 锚点全过 |
| A1 区分度 | PASS | 66.7% 树 Q_A∈[0.2,0.8] |
| A5 规则不敏感 | PASS | 主规则 vs 替代规则 Spearman ρ=0.7775 |
| A3 负对照 | 已知限制 | v1 设计缺陷 + v2 前提假设错误，A5+A1 已覆盖 |
| A2 域匹配 | 描述性 | Q_A=结构效度指标非内容质量指标，与 judge coverage 定位不匹配 |
| B1 辅助轴 | 描述性 | ρ=-0.3405 负相关，B 轴降级为描述性统计 |

**GPU 域 70 唯一树**（t53b dedup 修正 12→15，_load_t53b_dedup 先扫 runs_sm_matched 再扫 runs 排除 3 文件 + 跳过已见 id）。

## 4. 扩展储备（不占 A 线）

- **模型推理树跨域**：Q7/Q6/Q10 跑模型生成推理树（非 gold 骨架）需 bench 构造，超出本提案范围。后续 bench 扩展提案时引用。
- **argmax 不变率 / Kendall τ-b / gold 随机化**：批 2 同树双分或 bench 扩展提案时引用。
- **A3 重新设计**：需重新设计前提假设（打乱结构非数值）。
- **A2 独立质量信号**：需换独立质量信号（非 judge coverage）。

## 5. 出处

- 跨域验证执行：idea53-tree-score-crossdomain.py（commit 025e78075）
- 跨域验证预注册：idea53-tree-score-crossdomain-prereg-20261202.md（commit 15c3ec37f）
- 跨域验证方案：idea53-tree-score-crossdomain-proposal-20261202.md（commit 6a33867da）
- 批 2 结案报告：idea53-tree-score-validity-batch2-closure-report-20261202.md（commit e1f484f05）
- 动机②"稳定"硬门槛判定：strategist 3 项裁决（4f1ab950）
- 方向裁决（A 收口 + C 域内深挖）：strategist 方向裁决（0332aaf0）
