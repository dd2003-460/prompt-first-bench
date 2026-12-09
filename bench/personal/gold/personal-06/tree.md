# personal-06 运动鞋 gold 树 v2（PB-11 深化版）

> **过程级分解 + 候选枚举 K1-K9(复用 PB-9 §3) + 值层三组字段 · 既有 v1 节点零改动（只增不删不改）**
> 节点数 **38**（json 机械数）· origin: ai · 2026-12-09 · PB-11 深化版

```
├─ N-0  每公里效用/成本  [div]  `U = (Cush + Grip + Aes) / C_km`
│  ├─ N-1  成本 C_km  [div]  `C_km = P / L_km`
│  │  ├─ N-1.1  鞋款价格 P  [leaf:S-a]
│  │  └─ N-1.2  鞋底寿命 L_km  [leaf:B1]
│  │     ├─ N-1.2.p1  寿命追踪协议定义  [proc:P1]
│  │     ├─ N-1.2.p2  里程与磨损数据采集  [proc:P2]
│  │     └─ N-1.2.p3  鞋底寿命汇总校准  [proc:P3]
│  ├─ N-2  效用 (Cush + Grip + Aes)  [add]  `U_util = Cush + Grip + Aes`
│  │  ├─ N-2.1  缓震/支撑 Cush  [leaf:B2]
│  │  │  ├─ N-2.1.p1  疲劳度自评协议定义  [proc:P1]
│  │  │  ├─ N-2.1.p2  缓震数据采集  [proc:P2]
│  │  │  └─ N-2.1.p3  缓震得分汇总校准  [proc:P3]
│  │  ├─ N-2.2  抓地 Grip  [leaf:B3]
│  │  │  ├─ N-2.2.p1  制动测试协议定义  [proc:P1]
│  │  │  ├─ N-2.2.p2  抓地数据采集  [proc:P2]
│  │  │  └─ N-2.2.p3  抓地得分汇总校准  [proc:P3]
│  │  └─ N-2.3  审美 Aes  [leaf:B4]
│  │     ├─ N-2.3.p1  外观投票协议定义  [proc:P1]
│  │     ├─ N-2.3.p2  审美数据采集  [proc:P2]
│  │     └─ N-2.3.p3  审美得分汇总校准  [proc:P3]
│  ├─ N-3  约束  [constraint]
│  │  ├─ N-3.1  运动类型（公路/越野/球类/步行）  [leaf:A1]
│  │  ├─ N-3.2  足型（脚宽/足弓高度）  [leaf:A2]
│  │  └─ N-3.3  路面（柏油/土路/碎石）  [leaf:A3]
│  └─ N-4  假设层  [constraint]
│     ├─ N-4.1  运动类型周频次/年里程  [leaf:A4]
│     ├─ N-4.2  预算  [leaf:A5]
│     └─ N-4.3  审美权重  [leaf:A6]
└─ N-6  候选集（K1-K9, 复用 PB-9 §3）  [enum]
   ├─ N-6.1  候选 K1 匹克态极闪现2  [leaf:S-a]
   ├─ N-6.2  候选 K2 安踏马孔多冠军2  [leaf:S-a]
   ├─ N-6.3  候选 K3 李宁赤兔5  [leaf:S-a]
   ├─ N-6.4  候选 K4 Nike Pegasus 41  [leaf:S-a]
   ├─ N-6.5  候选 K5 Saucony Ride 16  [leaf:S-a]
   ├─ N-6.6  候选 K6 ASICS Novablast 5  [leaf:S-a]
   ├─ N-6.7  候选 K7 Hoka Clifton 9  [leaf:S-a]
   ├─ N-6.8  候选 K8 Adidas Ultraboost Light  [leaf:S-a]
   └─ N-6.9  候选 K9 Salomon Speedcross 7  [leaf:S-a]
```
**图例**　`leaf S-a` 公开可查｜`leaf B#` 黑盒｜`leaf A#` 假设｜过程节点 `proc:P1/P2/P3`=协议定义/数据采集/汇总校准｜`enum`=候选枚举。新增节点全带值层三组字段(constant_of / contradiction_status+observed_at / pending_verify) + definition。

## PB-11 新增：候选枚举（N-6 下，复用 PB-9 §3 候选规格表，全为估计）
| 节点 | 候选 | 类别 | 价格 lo/mid/hi(估) | 鞋底寿命 km(估) |
|---|---|---|---|---|
| N-6.1 | K1 匹克态极闪现2 | 公路 | 280/329/380 | 350-550 |
| N-6.2 | K2 安踏马孔多冠军2 | 公路 | 430/499/620 | 450-700 |
| N-6.3 | K3 李宁赤兔5 | 公路 | 700/799/900 | 500-800 |
| N-6.4 | K4 Nike Pegasus 41 | 公路 | 780/899/1020 | 550-850 |
| N-6.5 | K5 Saucony Ride 16 | 公路 | 780/899/1020 | 550-850 |
| N-6.6 | K6 ASICS Novablast 5 | 公路 | 950/1090/1240 | 550-850 |
| N-6.7 | K7 Hoka Clifton 9 | 公路 | 1130/1295/1470 | 450-700 |
| N-6.8 | K8 Adidas Ultraboost Light | 公路 | 1130/1299/1470 | 500-800 |
| N-6.9 | K9 Salomon Speedcross 7 | 越野 | 1040/1190/1360 | 600-1000 |

## PB-11 新增：过程链（测法叶子展开 协议→采集→汇总校准）
| 父节点(测法) | 过程节点 | 判对错标准 |
|---|---|---|
| N-1.2 鞋底寿命(累计里程+目测压缩) | N-1.2.p1/p2/p3 | 里程源连续+检查点齐全; L_km 落 [500,1000]km 附近(±30%) |
| N-2.1 缓震(长距离疲劳自评+测评) | N-2.1.p1/p2/p3 | 轮换随机化+测评>=3 家; Cush 与自评偏差<=2 分 |
| N-2.2 抓地(湿滑制动距离实测) | N-2.2.p1/p2/p3 | 路面湿润可控+每候选>=3 次; Grip 与制动距离单调一致 |
| N-2.3 审美(外观投票+社群口碑) | N-2.3.p1/p2/p3 | 投票>=10 人盲排+口碑>=5 条; Aes 与得票率单调一致 |
