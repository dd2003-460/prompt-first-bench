# 03 Actions: 基于已核验证据制定行动计划

## [s1] 收集本地素材
- depends: 
- output: 素材清单
- accept: 数量与来源标注
- owner: agent

## [s2] 整理证据
- depends: s1
- output: 证据表
- accept: 每条证据有来源
- owner: agent

## [s3] 撰写结论
- depends: s2
- output: 结论稿
- accept: 结论全部有引用
- owner: agent

## [s4] 独立核验
- depends: 
- output: 核验报告
- accept: 第二来源交叉
- owner: agent

## [su] 登录 ego-browser 账号
- depends: 
- output: 登录态
- accept: 页面显示已登录
- owner: user
