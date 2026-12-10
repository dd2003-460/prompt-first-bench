# origin: ai · 2026-12-10 · 四层研究产物命名规范（idea → 题目 → 过程 → 结果）
# 原则: 规范只管增量; 存量不物理改名, 用映射表桥接 (git 历史 + 引用安全)

## 四层结构

```
idea (#N, IDEA-INDEX)
  └─ 题目 (q<N>-<slug>.txt, bench/questions/REGISTRY.md)
       ├─ 过程 (runs: q<N>-<exp>-r<M>.json)
       └─ 结果 (results: q<N>/<exp>-report-<date>.md + 同名 .json)
```

每层一个唯一编号，下层引用上层编号——从任一产物可向上溯源到 idea，向下找到全部 runs 和结果。

## 各层规范（增量强制）

### 1. idea
- 编号: `#N`（IDEA-INDEX.md 递增，pfb/modules/IDEA-INDEX.md）
- 状态字段: 存活/否决/排队（IDEA-INDEX 内）

### 2. 题目
- 文件名: `q<N>-<slug>.txt`，slug 小写连字符
- 注册: bench/questions/REGISTRY.md（新题从 q29 起）
- 正典性: 每题只有一个正典题面文件；变体（如 T0-35 cold）放 `bench/tasks/` 带 task-card，不改题面

### 3. 过程（runs）
- 目录: 实验线自己的 runs 目录（如 experiments/stage-ablation/ablation-runs/）
- 文件名: `q<N>-<exp>-r<M>.json`
  - N = 题号（q0-q28）
  - exp = 实验臂/配置短名（s5/sm/mech/tco…）
  - M = 轮次（r1, r2…）
- 判分伴生: 同前缀 `_judge.json`（沿用现有惯例）
- **manifest 字段**（新 run 的 json 必带，供机器溯源）:
  ```json
  {"meta": {"question": "q0", "exp": "s5", "round": 3, "model": "...", "prompt_hash": "sha256:...", "started_at": "ISO8601"}}
  ```

### 4. 结果（results）
- 每题一个结果档案目录: `bench/results/q<N>/`
- 内容: `<exp>-report-<YYYYMMDD>.md`（人读: 数字+出处+口径）+ 同名 `.json`（机器读: 原始统计）
- 报告必带: 每个数字标来源文件/commit（number-audit 口径）
- 论文级结果（进 tex 的）额外进 number-audit 重跑

## 存量映射表（历史 run 前缀 → 题号）

| 旧前缀 | 题 | 说明 |
|--------|-----|------|
| t0 / t0_mech* / r5e / t20b / t22 / t24 / t26 / t27 / t28 / t35 | q0 | T0 27B 部署各实验臂 |
| q1 / q-q1 / gpu_formula_r* | q9 | GPU H100 题 |
| sm-* (stage-ablation 主批) | 混合 | 早期批跑, 按文件内 spec_id 字段归属（Q01-Q10 → q10-q14 技术域 / personal → q1-q8） |
| idea53-* | 无题（idea 直驱） | idea53 理论探针, 归 IDEA-INDEX #53 |
| pernode-* | q0 | T0 逐节点判分 |
| mech-* | q0 | 机械 judge 探针 |

存量文件**不改名**；需要按题聚合时用映射表 + 文件内 spec_id/question 字段查询。

## 生效规则

1. 今天（12-10）起新 run 必须带 meta 字段 + 新命名；旧 run 重跑时按新命名落新文件（旧文件不动）。
2. 新结果报告一律进 bench/results/q<N>/，不再散落在实验目录。
3. 违规检查: 每周 project-tidy 体检加一条——bench/results/ 下无孤儿报告、新 run 无缺 meta 字段。
