# OSF 预印本提交记录

# origin: ai

## 状态：已提交 · Pending pre-moderation（2026-11-29）

- **平台**：OSF Preprints / ECSarXiv（Electronic & Computer Systems）
- **Preprint ID**：`Jmepz_v1`
- **URL**：https://osf.io/preprints/Jmepz_v1/
- **状态**：Pending — ECSarXiv 用 pre-moderation，moderator 批准后才公开可检索并分配 DOI
- **提交时间**：November 29, 2026
- **Version**：1
- **文件**：paper-tmlr.pdf（匿名版；上传版 MD5 d5205ae6811632c7ef43ca437e2e6495；本地新版含 AI Disclosure 节 + 短标题，MD5 1bd6766cb7d2344e7dcd80f8597688c2，待审核通过后替换上传）

## 元数据
- 标题：A Precomputable Scoring Standard for Open Problems（2026-11-29 从 150 字符长标题缩短，OSF 已改并 API 验证；旧标题：...Negative-Controlled Conditional-Information Criterion (First Instantiation: GPU Bottleneck Diagnosis)）
- **Author**：yifeng xiao（Administrator, Bibliographic）
- **License**：CC-BY 4.0 International
- **Subject**：Physical Sciences and Mathematics / Computer Sciences / Other Computer Sciences
- **Assertions**：COI=No, Public Data=Not Applicable, Prereg=Not Applicable

## ✅ AI 披露已补（2026-11-29）
paper-tmlr.tex 末尾加 `\section*{AI Assistance Disclosure}`，重编译 PDF（MD5 37e495cec8f18a352600feefc8e157f0，commit 267e8f93c）。
- 披露文案：*"This work was assisted by AI in drafting and computational analysis. Direction, content decisions, and final approval are the author's."*
- **注意**：OSF 上 PDF v1 仍是无披露的旧版（d5205ae6...），pending 状态换不了文件。但 **abstract 已补披露句并落库**（2026-11-29，description 字段 1968 字符，API 读回确认，date_modified 18:46）。送审版本现带 AI 披露（abstract 层）；PDF 正文披露段待审核过后用 Update 换 37e495ce 版。

## 账号
- OSF 账号：xyifeng81@gmail.com（已激活，经密码重置流程）
- 作者联系/机构（后续填 profile）：xiaoyifeng25@mails.ucas.ac.cn
  1. School of Fundamental Physics and Mathematical Sciences, Hangzhou Institute for Advanced Study, UCAS
  2. University of Chinese Academy of Sciences
  3. Institute of Theoretical Physics, Chinese Academy of Sciences
