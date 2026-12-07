# data · learn-to-think（物理位置登记，不搬迁）
# origin: ai · 2026-12-08

## 协议
- `data/decomposition.md` — 分解树 + 目标（入口）
- `exp03-armc-prereg-20261125.md` — 臂 C 预注册（三臂条件/采样参数/四维判据/H1/失败降级）
- `lossless-criterion-operationalization.md` — 无损判据操作化（三维 = 压缩比/ε_rep/ε_pred）
- `data/lossless-roundtrip-criterion.md` — 无损往返判据定义

## 实验
- `exp03-armc/run_armc.py` — 臂 C runner（3 次独立采样调 8787，dry-run 已验证）
- `exp03-armc/raw_outputs.json` — 臂 C 原始输出（post-pilot 队列 STEP4 产出）
- `exp03-armc/scoring.md` — 臂 C 评分

## 判决
- `report.md` — 04-verify 前后对照（协议层 5 项全 ✅ 达标；数据层当时待队列出数）
- `design.md` — 02-design 改动设计（4 改动项，全 git revert 可回滚）

## 缺口
素材缺口：report.md 记录数据层"~10:00 后出数"，但本单元无 armc 出数后的最终判决文件
（exp03-armc/ 下只有 runner/原始输出/评分，未见 05-generalize 泛化判决）。
05 节泛化判据（域锚点迁移）是否执行，素材不足，未写。
