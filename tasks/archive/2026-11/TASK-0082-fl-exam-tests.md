# TASK-0082 french-learner backend 批 3：exam.py 单元测试

- **状态**：已完成（自测通过：unittest 247/247 合并绿；mock 测试无真机验收环节）
- **优先级**：中
- **项目**：french-learner
- **创建日期**：2026-11-21
- **完成日期**：2026-11-21

## 原始需求

夜班深度巡库优化项 OP-07：exam.py 客观/主观判分、敏感字段白名单投影零下发、重复交卷幂等分支（GLM 部分 mock），契约 ARCHITECTURE_EXAM.md。

## 需求分析

- **目标**：考级模拟判分与安全投影回归护栏（core exam.py + routers/exam.py 交卷管线）
- **改动点**：backend/tests/ 新增 test_exam.py（1017 行，61 例）
- **涉及数据**：exam_papers.json 只读；GLM 双层保险 mock（无 key 短路 + _glm_post fail-loud）

## 方案（已确认）

- **实现思路**（夜间章程代行确认，依据 docs/night_ops.md §2/§4.3 + 深度巡库侦察报告）：范围扩展到 routers/exam.py（落库在路由层，沿 test_grammar.py 直跑协程先例）；敏感字段护栏双层（字段集恰好相等 + JSON 序列化字段名扫描）
- **改动点清单**：仅新增 tests/test_exam.py，产品代码零改动
- **风险与限制**：重复交卷不幂等是契约 §2.2【锁定】决策，按现状固化
- **用户确认日期**：2026-11-21（夜间章程代行）

## 子任务

- [x] 实现 unittest 61 例（实现者；错误协议 1 次闭环——MagicMock side_effect 优先级根因分析）
- [x] 父复核全绿（discover 247/247 合并绿；基线含并行车道 test_gamify/grammar/listen 69 例）
- [x] french-learner 仓库提交（bd563eb）+ 主仓库归档

## 验收标准

- [x] unittest 全绿（247 例合并，自测通过）
- [x] 敏感字段投影零下发断言通过（四类敏感字段 JSON 级零命中 + 白名单恰好相等，自测通过）
- [x] 零网络零 GLM；不改产品代码（git status 确认，自测通过）

## 变更记录

- 2026-11-21 夜班创建（领号 next_id 81→82，提交 ba089c8）
- 2026-11-21 实现者交付 + 父复核通过，french-learner 提交 bd563eb；**契约偏差 1 项 + 观察 4 项只记录不修**（契约 §1 函数命名与实现不符建议下次修订对齐；core 无入参兜底依赖 routers 40001 先兜底；防御性死分支无害；魔法数字 5000 未引用常量）；实现者消耗约 181.1 万 tokens
