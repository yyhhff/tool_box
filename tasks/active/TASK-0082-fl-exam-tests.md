# TASK-0082 french-learner backend 批 3：exam.py 单元测试

- **状态**：进行中
- **优先级**：中
- **项目**：french-learner
- **创建日期**：2026-11-21
- **完成日期**：

## 原始需求

夜班深度巡库优化项 OP-07：exam.py 客观/主观判分、敏感字段白名单投影零下发、重复交卷幂等分支（GLM 部分 mock ai._glm_post），契约 ARCHITECTURE_EXAM.md。

## 需求分析

- **目标**：考级模拟判分与安全投影回归护栏
- **改动点**：backend/tests/ 新增 test_exam.py
- **涉及数据**：exam_papers.json 只读；GLM 全 mock；零网络

## 方案（已确认）

- **实现思路**（夜间章程代行确认，依据 docs/night_ops.md §2/§4.3 + 深度巡库侦察报告）：主观题 GLM 部分 mock ai 模块；敏感字段（answer/answer_idx/explanation_zh 等四类）GET 投影零下发断言；重复交卷幂等按源码实际行为固化
- **改动点清单**：仅新增 tests/test_exam.py，不改产品代码
- **风险与限制**：不碰并行车道文件
- **用户确认日期**：2026-11-21（夜间章程代行）

## 子任务

- [ ] 实现 unittest（实现者）
- [ ] 父复核全绿（与既有 225 例合并）
- [ ] french-learner 仓库提交 + 主仓库归档

## 验收标准

- [ ] unittest 全绿（合并 225+ 例）
- [ ] 敏感字段投影零下发断言通过
- [ ] 零网络零 GLM；不改产品代码

## 变更记录

- 2026-11-21 夜班创建（领号 next_id 81→82）
