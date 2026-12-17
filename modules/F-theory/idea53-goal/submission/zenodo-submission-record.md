# origin: ai
# Zenodo 预印本发布记录 — Idea-Index #53 (Precomputable Scoring Standard)

> Review 评价（按版本归档）见 `review-ledger.md` — 本记录只管发布事实，review 归台账。

## 状态: ✅ 已发布 (2026-11-29)

| 项 | 值 |
|---|---|
| DOI | **10.5281/zenodo.24651790** |
| URL | https://zenodo.org/records/24651790 |
| 版本 | v1 |
| 发布时间 | 2026-11-29 12:37:23.955 UTC (= 北京 20:37:23, API `created` 字段, 秒级) |
| 类型 | Publication / Preprint |
| License | CC BY 4.0 |
| 作者 | Xiao, Yifeng (solo) |
| 文件 | paper-tmlr.pdf, md5 `1bd6766cb7d2344e7dcd80f8597688c2`, 294.5 kB |
| 账户 | xyifeng81@gmail.com (GitHub OAuth, 账号 codingdd2003) |

## 元数据

- Title: Precomputable Scoring Standard for Open Problems: A Diagnostic Protocol and Negative Results
- Publication date: 2026-11-29
- Copyright: Copyright (C) 2026 Yifeng Xiao
- Visibility: Public
- Community: 无 (Zenodo 根库)
- Description: 未填 (发布时跳过, 后续可通过 API/页面补 metadata)

## 发布路径记录

1. OSF/ECSarXiv 通道: ❌ 拒稿 (领域错配, 电化学库收 CS 稿, 见 osf-submission-record.md)
2. arXiv: ⏸ 推迟 (2026-01-21 政策后需个人背书, 背书邮件会暴露给导师, 与"先不告诉老师"策略冲突; 等成果成熟+导师背书)
3. **Zenodo: ✅ 本次完成** — 零门槛 (无审稿/无背书), GitHub OAuth 注册 (2FA 手机推送), 上传+发布, 即时 DOI+时间戳

## v3 (2026-11-29 加固版)

| 项 | 值 |
|---|---|
| DOI | **10.5281/zenodo.24652604** |
| URL | https://zenodo.org/records/24652604 |
| 文件 | paper-tmlr-preprint.pdf, md5 `1e6aaea6bafcbb7aa2539365f837cfd6`, 296.3 kB (9 页) |
| 变更 | 盲测后文本加固: 软化 I(Y;A) undefined 措辞 + 新增 Validity boundary 段 (model-relative 声明, 回应 prior=truth 循环性质疑) |
| 全版本 DOI | 10.5281/zenodo.24651789 (恒解析到最新版) |
| Description | 已补 (2026-11-29, 两段: ①信息论评分标准+诊断协议+诚实负结果+validity boundary ②机械 judge 定位 — deterministic/rule-based mechanical judge, 无 ground-truth 场景, deterministic evaluation workflow, preregistered evaluation baseline, 供自动评估器与人工评审共同校验) |
| 检索入口审计 | 2026-11-29 完成: Zenodo 搜索**索引 description 全文**(实证: "mechanical judge" 精确短语命中 1 条=我们, 该词全站唯一=完美坑位); 通用词 ("deterministic evaluation" 105 条/"preregistered evaluation" 141 条) 我们进不了首页 10 条——预期内, 通用词拼不过存量, 坑位价值在 niche 词独占 |

版本链: v1 `10.5281/zenodo.24651790` → v2 `10.5281/zenodo.24651962` (clean header) → v3 `10.5281/zenodo.24652604` (加固版, 当前最新)

## 后续

- [x] 补 Description 元数据 (2026-11-29 完成, 经 UI draft + publish; 过程中 API PUT 曾冲掉 draft 字段, 已用 UI 逐项恢复: author/resource_type/license/publisher/copyright)
- [ ] TMLR 投稿时声明 "preprint available at 10.5281/zenodo.24651789" (全版本 DOI, 恒指最新版)
- [ ] arXiv 待导师背书后发 (Zenodo+arXiv 双发是标准做法, 不算 dual submission)
- [ ] 成果成熟后向导师完整披露

## 备注

- 发布后文件不可更改 (Zenodo 规则), metadata 仍可更新
- 时间戳锁定: Zenodo 服务器记录 2026-11-29 发布, 作为该版本论文的时间证据
