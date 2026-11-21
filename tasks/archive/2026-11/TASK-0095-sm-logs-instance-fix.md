# TASK-0095 service_manager /api/logs 必 500 修复（实例绑定一行）

- **状态**：已完成（自测通过：44/44 绿，create=True 规避已去除——实例属性真实验证）
- **优先级**：高
- **项目**：service_manager
- **创建日期**：2026-11-22
- **完成日期**：2026-11-22

## 原始需求

TASK-0073 父复核证实的真实缺陷（验收清单第 5 条"一行修复最急"）：server.py:50 引用 `manager.CACHE_DIR`，但 `ServiceManager.__init__` 未绑定实例属性 → AttributeError → /api/logs 生产必 500。

## 需求分析

- **目标**：日志查看功能修复 + 记录缺陷的基线测试转绿
- **改动点**：backend 同级 service_manager.py `__init__` 补 `self.CACHE_DIR = CACHE_DIR` / `self.LOGS_DIR = LOGS_DIR` 绑定（main 直改边界：单行修复）

## 方案（已确认）

- **实现思路**（夜间章程代行确认，单行缺陷修复 main 直改边界）：__init__ 补两行实例绑定；test_server_api.py 的 create=True 规避断言改为真实验证（绑定后无需 create）
- **改动点清单**：service_manager.py（2 行）+ test_server_api.py（断言还原为非 create）
- **风险与限制**：无（行为纯增益）

## 子任务

- [x] 修复 + 测试断言还原（__init__ 绑 self.CACHE_DIR/self.LOGS_DIR；test_server_api 去除 create=True 规避 + 文档块更新）
- [x] 父复核全绿（service_manager 44/44 绿；语法 parse OK）
- [x] 提交 + 归档

## 验收标准

- [x] 全量测试全绿且 CACHE_DIR 相关用例不再依赖 create=True 规避（44/44）
- [x] server.py /api/logs 逻辑真实可用（绑定后属性存在，get_logs 路径拼接恢复）

## 变更记录

- 2026-11-22 夜班创建（领号 next_id 94→95，提交 996d3c7）
- 2026-11-22 修复完成（父 agent 亲手单行修复，main 直改边界），归档
