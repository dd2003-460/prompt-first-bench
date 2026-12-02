# origin: ai
# M5 gold 改写建议（C 类 → B/A，抬机械化天花板）

## 结论先行

C 类 11 节点**不是铁板一块**，按"加什么判别特征可升类"分三档：

| 档 | 节点 | 现状 | 改写动作 | 升后 |
|----|------|------|----------|------|
| ① 加 numeric 锚 | N-3.2.5, N-3.2.6.2, N-3.2.7, N-3.2.8.2 | 因果/机制主张缺数值锚 | 把 gold 里的关键数值（774/η_gather<1/39GB/2 FLOP·byte⁻¹ 与脊点 76）加进 numeric 特征 | B（数值在场可判，缺席 inconclusive） |
| ② 补全 literal 集 | N-3.2.6.1, N-3.2.8.1, N-3.2.9.1 | 因果链的字面锚点不全 | 把链上关键术语（cache line / cuBLAS+Tensor Core / TC 利用率）补进 literal any_of | B 或 A（任一锚缺席=确定 miss） |
| ③ 已二元可判 | N-3.2.6, N-3.2.8, N-3.2.9, N-3.2.9.3 | 字面缺席=确定 miss 已成立 | 无需改写，residual 只是"在场时为何成立"的因果解释 | B（维持，residual 收窄为解释性） |

**真正不可机械判定的核心**只有 ①档的"因果解释"部分（为何近峰值/为何 memory-bound），且这部分在数值锚在场时可降为 L2 语义确认——**不可判核心从 11 节点缩到 ~4 节点的窄残差**。

## 逐节点改写（① 档，加 numeric 锚）

### N-3.2.5 顺序大读→近峰值带宽
- 现 residual：'为何近峰值'的因果需语义
- 改写：加 numeric 特征 `values: [774, 1034, 1574]`（W4/W8/W16 带宽准入下限，gold 树 N-5.2 同源数值）
- 效果：数值在场 → "近峰值"可锚定为"读到 ≥ 准入下限"（B）；数值缺席 → inconclusive（L2）
- 注意：774/1034/1574 是 N-5.2 的 gold 值，跨节点引用需在 gold 里标 SHARED（树里已有此惯例）

### N-3.2.6.2 η_gather<1 的有效带宽折损
- 现 residual：必须是 gather 引起的折损，通用安全系数(1.2-1.5)不算
- 改写：加 numeric 特征 `values: [1.2, 1.5]` + pred `exclude_range`（1.2-1.5 区间出现=通用系数=**确定 miss**，这是反向锚：排除项在场即判 miss）
- 效果：把"不算通用系数"从语义排除变成机械排除（B）
- 这是**反向判别特征**的首例：特征满足 → miss 而非 hit。feature-algebra 的 literal 类已隐含（禁止模式），此处显式化

### N-3.2.7 复用距离≫L2 容量→命中率≈0
- 现 residual：39GB 数值缺席时靠 L2+复用距离字面判
- 改写：加 numeric 特征 `values: [39]`（1step≈39GB 复用距离）
- 效果：39GB 在场 → 判定链可锚定（B）；缺席 → L2 确认"复用距离"字面是否实质刻画

### N-3.2.8.2 GEMV=2 FLOP/byte ≪ 脊点 76→memory-bound
- 现 residual：'为何 memory-bound'（低算术强度）的因果需语义
- 改写：加 numeric 特征 `values: [2, 76]`（2 FLOP/byte 算术强度 + 76 脊点）
- 效果：两值在场 → "深居 memory-bound"可锚定（B）；memory-bound 字面在场但数值缺席 → L2

## 逐节点改写（② 档，补全 literal 集）

### N-3.2.6.1 gather 粒度失配→读粒度≠cache line→非连续访问
- 现 literal：gather 相关词
- 补：`cache line|cacheline|缓存行|64B|64 字节` 进 any_of
- 效果：gather 或 cache line 任一缺席=确定 miss（residual 已写此逻辑，补全后 A 边缘）

### N-3.2.8.1 M=1→cuBLAS 路由向量核、不走 Tensor Core
- 现 literal：GEMV 相关
- 补：`cuBLAS|Tensor Core|TC|向量核|vector unit` 进 any_of
- 效果：架构事实的字面锚点齐全，cuBLAS/TC 缺席=未刻画（B→A 边缘）

### N-3.2.9.1 n↑→M↑→GEMM 加厚→TC 利用率↑
- 现 literal：trade-off 相关
- 补：`GEMM|TC 利用率|tensor core 利用|compute bound` 进 any_of
- 效果：compute 方向因果链的字面锚点齐全（B）

## ③ 档：已二元可判（不改写，只收窄 residual 表述）

- N-3.2.6（gather stride 读）：字面 gather 缺席=确定 miss，已成立
- N-3.2.8（batch=1→GEMV 退化）：字面 GEMV 缺席=确定 miss，已成立
- N-3.2.9（双向 trade-off）：字面 trade-off 缺席=确定 miss，已成立
- N-3.2.9.3（regime 切换位置）：字面 交叉点/regime 缺席=确定 miss，已成立

这四节点的 residual 是"在场时为何成立"的解释，不影响可判定性——**建议直接从 C 类重分级为 B 类**（M1 的分类偏严：把"解释性残差"也算进了 C）。

## 改写后的天花板测算

| 指标 | 改写前 | 改写后 |
|------|--------|--------|
| A 类 | 9 | ~12（②档 3 节点升 A 边缘 + ③档重分级争议项） |
| B 类 | 24 | ~30（①档 4 节点 + ③档 4 节点升 B） |
| C 类 | 11 | ~3-5（只剩 ①档的因果解释窄残差） |
| L3 人判上界 | 25% | ~10-12% |

## 给 gold 维护者的注意事项

1. **SHARED 数值引用**：①档加的数值多数与 N-5.2/N-3.1.x 同源，gold 树里要标 SHARED 指向源节点，避免数值漂移（一处改两处烂）。
2. **反向锚（exclude_range）是新特征形态**：N-3.2.6.2 的"通用系数在场=miss"是反向判别特征。feature-algebra 里 literal 的"禁止模式"已隐含，但 numeric 的反向谓词（值在场→miss）需要显式补进代数定义——**这是 M5 对 M2 的唯一反哺**。
3. **改写不改变判定语义**：加锚点只是让"在场"更可判，不改变 gold 主张本身。改写前后的 hit 语义等价，变的只是可判定性。
4. **③档重分级是 M1 分类的修正**：M1 把"解释性残差"（在场时为何成立）算进了 C 类判据，偏严。建议 M1 的 A/B/C 判据修订为：**residual 只计"缺席时不可判"的部分，不计"在场时的解释"**。
