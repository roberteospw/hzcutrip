# tests 测试

## 目录结构

| 子目录 | 内容 | 测试层级 |
|---|---|---|
| unit/test_utils.py | 个性标签、信誉分、契合度、AA 分摊、JSON 序列化等工具算法 | 单元测试（白盒） |
| unit/test_auth.py | 密码哈希、令牌签发/校验、令牌失效与用户状态拦截 | 单元测试（白盒） |
| unit/test_api_auth.py | 注册校验、登录拦截、资料更新回读等认证接口 | 单元测试（接口级） |
| integration/test_integration.py | 发帖—申请—审批—入队—记账—结算—互评—后台审核主流程 | 集成测试 |

## 执行方式

环境依赖：Python 3.11+、pytest、FastAPI、SQLAlchemy、httpx。

```
python -m pip install pytest fastapi sqlalchemy pydantic python-multipart httpx
python -m pytest tests/ -q
```

测试使用内存 SQLite（StaticPool）与 FastAPI TestClient，不污染运行期 data.db；每个用例前自动清库重建，结果可重复执行。

## 执行记录

最近一次执行：2026-12-13，共 42 条用例，全部通过（0 失败、0 错误）。结果文件：`tests/unit/pytest-result.xml`。
