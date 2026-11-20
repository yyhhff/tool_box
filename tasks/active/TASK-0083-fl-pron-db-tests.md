# TASK-0083 french-learner backend 批 4：pronunciation.py + db.py 单元测试

- **状态**：进行中
- **优先级**：中
- **项目**：french-learner
- **创建日期**：2026-11-21
- **完成日期**：

## 原始需求

夜班深度巡库优化项 OP-08：pronunciation.py（规则 JSON 加载/校验/缓存降级，读 pronunciation_rules.json 稳定文件）+ db.py（tmp DB 路径 CRUD/布尔转换）。

## 需求分析

- **目标**：读音规则数据底座与数据库层的回归护栏
- **改动点**：backend/tests/ 新增 test_pronunciation.py + test_db.py
- **涉及数据**：pronunciation_rules.json 只读；DB 用 tmp 路径；零网络

## 方案（已确认）

- **实现思路**（夜间章程代行确认，依据 docs/night_ops.md §2/§4.3 + 深度巡库侦察报告）：INPUT_FILE/DB_PATH mock 重定向；规则校验降级分支覆盖；db CRUD/布尔转换/约束行为固化
- **改动点清单**：仅新增两个测试文件，不改产品代码
- **风险与限制**：db.py 公共区只测不修；并行车道文件不碰
- **用户确认日期**：2026-11-21（夜间章程代行）

## 子任务

- [ ] 实现 unittest（实现者）
- [ ] 父复核全绿（与既有 247 例合并）
- [ ] french-learner 仓库提交 + 主仓库归档

## 验收标准

- [ ] unittest 全绿（合并 247+ 例）
- [ ] 零真实 data/ 与 yaya.db 读写
- [ ] 不修改产品代码

## 变更记录

- 2026-11-21 夜班创建（领号 next_id 82→83）
