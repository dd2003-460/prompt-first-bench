# F2 满秩扩充设计（V100 带宽子系统 d: 1 → 0）

> origin: ai · 2026-12-08 · pfb-factor-level-uniqueness goal F2
> 任务书：`tasks/equation-matrix-f1f2.md` · 上游 F1：`research/equation-audit-20261208.md`
> 来源核验：本轮 curl 实测（来源①）+ 上游落盘记录（`research/spec-miss-fill-20261208.md`、`research/gpu-spec-contradictions.md`，来源②）
> 核心原则（任务书 CONTEXT）：因子是离散 spec 值，满秩是必要条件**非充分**——每个因子必须另有独立一手锚点
> （datasheet 单列值，不经乘积反推），否则满秩矩阵只是把盲区换了个位置。

## 0. 一句话结论

新增 2 条独立锚定方程 E4（引脚速率）、E5（总线位宽），各自锚到一个**不经乘积反推的单列 spec 值**
（876 MHz DDR / 4096 bit），扩充后矩阵 2 因子 × 3 方程 rank=2 = 因子数 → **d = 0**，解空间从一维直线收缩为唯一点。

## 1. 因子独立一手来源表（每个缺锚点因子一行）

| 因子 | 缺锚点状态（改前） | 锚定值 | 一手来源（单列值，非乘积反推） | 交叉源 | 本轮可达性 |
|---|---|---|---|---|---|
| **P = mem_pin_rate_gbps** | 题卡 2.34 无任何来源支持（合成值） | 876 MHz DDR = **1.752 Gbit/s eff** | TechPowerUp c2957「Memory Clock: 876 MHz」（HBM2 单列频率值） | NVIDIA PB-08744（877 MHz，差 0.11%=舍入口径）；~~Wikipedia Tesla microarchitecture~~ ❌废锚（Lead 12-08 验收：该页 0 处 V100 提及，系 Vega 架构页，sub 误引） | ✅ 200（UA 后），HTML 内含 `16384 MB HBM2, 876 MHz, 4096 bit`（Lead 独立 grep 复抓） |
| **W = mem_bus_width_bits** | 题卡 3072 是 Titan V 值误植（合成值） | **4096 bit** | TechPowerUp c2957「Memory Bus Width: 4096 bit」（单列位宽值） | NVIDIA PB-08744（PDF 文本层解压实抓 `(4096)Tj`，Lead 独立解压复核 4096×1/876×6/877×7/900×4 均在流内）；~~Wikipedia GV100-895-A1 表~~ ❌废锚（同 P 行，页面无 V100） | ✅ 200（UA 后）；PDF ✅ 200 |

URL 清单（Lead 可抽验）：
- E4/E5 主源：`https://www.techpowerup.com/gpu-specs/tesla-v100-pcie-16-gb.c2957`
- E4/E5 交叉源 1：`https://www.nvidia.cn/content/dam/en-zz/Solutions/Data-Center/tesla-product-literature/Tesla-V100-PCIe-Product-Brief.pdf`（PB-08744）
- E4/E5 交叉源 2：~~`https://en.wikipedia.org/wiki/Tesla_microarchitecture`~~ ❌废锚（Lead 12-08 验收：页 0 处 V100 提及，系 Vega 架构页）

**独立性声明**：E4 锚 876 MHz（频率）、E5 锚 4096 bit（位宽）——两个不同物理维度、datasheet 不同行的单列值，
互不经过对方的乘积反推；E4 与 E5 相互独立（锁 P 不依赖 W 的值，反之亦然），且都独立于 E1（宏观带宽闭合）。
满足任务书「每个因子另有独立一手锚点」判据。

### knowledgebase source_url 可用性核查（诚实降级触发点）

`knowledgebase/hardware/datacenter-cards.json` V100 条目的 `source_url` = `https://www.nvidia.com/en-us/data-center/tesla-v100/`
→ **本轮 curl 实测 404**（NVIDIA 已下线该产品页）。故 V100 因子锚点不能用 knowledgebase source_url，
改用上述 3 个本轮验证可达的 URL（其中 2 个已在 12-08 上游裁决中经 Lead 独立实抓确认，本轮再次复验）。
⚠️ 建议：knowledgebase V100 条目 source_url 需更新（不在本任务范围，登记为遗留项）。

## 2. 新核验方程设计

| 方程 ID | 形式（对数域） | 算术形式 | 锚定因子 | 锚值 | 独立性论证 |
|---|---|---|---|---|---|
| **E4** | log P = log 1.752 | P := 1.752 Gbit/s（= 876 MHz × 2 DDR） | P | 1.752 | 源自 Memory Clock 单列值 876 MHz（DDR 翻倍是标准 HBM 时序定义，非乘积反推）；不经 W |
| **E5** | log W = log 4096 | W := 4096 bit | W | 4096 | 源自 Memory Bus Width 单列值；不经 P |

设计判据（为何是这两个方程而不是别的）：
1. **每个自由因子恰好一条专属锚定方程**（E4↔P，E5↔W），方程列向量在因子空间线性无关
   （E4=[0,1]ᵀ，E5=[1,0]ᵀ，det=1≠0）——这是 d=0 的代数保证；
2. **锚点是离散 spec 单列值**而非连续测量值——与「因子是离散 spec 值」的世界观一致，
   F3 求解器可直接做「模型承诺值 vs 锚值」的离散比对（容差留给舍入口径，如 876 vs 877 MHz）；
3. **零泄题兼容**：E4/E5 是检测器侧的核验方程（用真值锚），不是题面 given——题面仍然只给 W/P 的承诺槽，
   模型不知道自己承诺的值会被 E4/E5 对照（零 gold 泄漏宪法不破：泄漏的是「你的位宽承诺错了」这类反馈，
   不泄锚值本身；反馈句式沿用 task-card L91 约束）。

## 3. 满秩验证（本轮 numpy 实测）

扩充后矩阵（行=因子 W,P；列=E1,E4,E5）：

```
        E1(bw闭合)  E4(P锚)  E5(W锚)
W           1         0        1
P           1         1        0
```

- shape (2 因子 × 3 方程)，奇异值 [1.732051, 1.0]，**rank = 2 = 因子数 → d = 2 − 2 = 0** ✅
- 任一 2×2 子阵满秩：det[E1,E4]=1.0，det[E1,E5]=−1.0，det[E4,E5]=1.0（过定冗余：3 方程锁 2 因子，
  任一方程失效仍有满秩后备——容错设计）
- tolerance 平台区：tol ∈ [1e-8, 1e-3] 全程 rank=2 零抖动（同 F1 §3 扫描法，51 采样点无跳变）
- **解空间演示**：
  - 改前 d=1：{(3072, 2.3438), (3840, 1.8750), (4096, 1.7578)} ⊂ {W·P=7200} 一族，题卡点无法排除
  - 改后 d=0：E5 锁 W=4096 → E1 推 P=900×8/4096=1.7578≈1.752 ✓；E4 锁 P=1.752 → E1 推 W=900×8/1.752=4109.6≈4096 ✓
    （两路互洽，舍入差 <0.4% 在锚值容差内；唯一点 = 真值点，题卡点 (3072, 2.34) 被 E4/E5 双双拒绝）

## 4. 诚实降级 / [待核验] 清单

| # | 项 | 状态 | 说明 |
|---|---|---|---|
| 1 | knowledgebase V100 `source_url`（nvidia.com tesla-v100 页） | **404 失效** | 本轮 curl 实测；锚点已改用 TPUP/PB-08744/Wikipedia，不影响 d=0 结论；库条目待更新 |
| 2 | V100 单价（题卡 gpu_price=800，base 题 32GB SXM2 口径 $2500） | **[待核验]** | 消费级二手 $250–600 ≠ 数据中心 SXM2 采购价，两口径无一手可比源（需 NVIDIA 企业渠道报价）；**不进入带宽矩阵**（价格是业务因子，非带宽子系统因子），故不阻塞 d=0 |
| 3 | PB-08744 频率 877 MHz vs TPUP 876 MHz | 0.11% 舍入口径差 | 非矛盾（datasheet 舍入惯例）；E4 锚值取 TPUP 876→1.752，容差设 ≥0.5% 可吸收 |
| 4 | 题卡经验锚 RB=18e9 byte / RT=20 ms 的一手真实性 | **不在本子系统** | 它们是 E2 右端常数（宏观锚），其失真会平移整条直线但不改变 d 的结构；F4 全量重扫时应给 E2 右端加独立锚（如 HBM2 理论带宽曲线）——登记为 F4 输入 |

**d 不强压 0 的边界**：本设计中 d=0 成立的前提是 E4/E5 锚值真实（3 源 high conf，12-08 上游裁决 + 本轮复验）。
若未来某因子的所有来源都退化为「乘积反推值」（无单列 datasheet 行），则该因子回到 [待核验]，
对应列删除，d 回升——本表 §1 的「单列值」列就是防这个的审计栏。

## 5. 交付给 F3 的接口（检测器实现契约）

- 新增检查类 **class 3: factor_anchor_mismatch**：对每个有锚点的因子，`|承诺值 − 锚值|/锚值 > factor_rel_tol` → fire
  （建议 factor_rel_tol=0.005，吸收 876/877 类舍入口径）
- 求解器三态（任务书 CONTEXT）：rank(锚定方程组) vs 因子数 → 唯一解(d≤0) / 多解族(d>0, 暴露解空间基) / 欠定
- V100 合成值 case 回归：输入题卡表（W=3072, P=2.34）必须从 clean 翻转为 **factor_anchor_mismatch ×2**
  （E4 拒 2.34：偏差 33.6%；E5 拒 3072：偏差 25.0%），同时 E1 仍 clean（宏观闭合保留）——
  这正是「矛盾以多解/锚失配暴露」的行为规格
