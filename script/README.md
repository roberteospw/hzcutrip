# script 脚本

| 文件 | 用途 | 使用时机 |
|---|---|---|
| init_db.sql | 建库建表（19 张表，对应 D1—D11） | 首次部署 |
| seed_demo_data.sql | 演示数据（3 个账号、2 支小队、10 条帖子） | 演示与测试 |
| check_consistency.py | 校验 DFD 加工编号、数据字典、需求编号三者一致性 | 每次文档变更后 |
| deploy.sh | 部署脚本（校内服务器） | M8 运行维护 |
