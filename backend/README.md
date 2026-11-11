# backend 后端

按模块分层：`routes → controllers → services → models`，中间件放 `middlewares`，工具放 `utils`。

| 模块目录 | 职责 | 对应需求 |
|---|---|---|
| controllers/auth | 学号注册、学籍人工审核、账号状态 | AUTH-FUNC-001—005 |
| controllers/match | 硬条件筛选、契合度计算、推荐列表、入队申请 | MATCH-FUNC-001—005 |
| controllers/post | 三类帖子发布、浏览筛选、收藏评论、审核 | COMM-FUNC-001—005 |
| controllers/team | 建队、审批、群聊、行程、投票、AA 记账、相册 | TEAM-FUNC-001—007 |
| controllers/reputation | 互评、信誉分计算、负面记录 | REP-FUNC-001—003 |
| controllers/admin | 学籍审核、举报处理、账号管控、台账导出 | ADMIN-FUNC-001—005 |

`models` 与 `docs/02-需求` 的 19 张表一一对应，新增表须先改数据字典再改代码。
