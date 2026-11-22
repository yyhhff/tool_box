# TASK-0100 french-learner 前端纯函数提取 + 测试扩展（里程碑：第 100 个任务）

- **状态**：worktree 开发完成（85bc53b，172 例绿）——**集成 blocked**：主工作区 french-learner 有并行会话大量未提交改动（backend 全线 + frontend），merge 被 Aborting 挡住；待并行会话收口后集成（§5.6/§6.1）
- **优先级**：中高
- **项目**：french-learner
- **创建日期**：2026-11-22
- **完成日期**：

## 原始需求

TASK-0099 D-6 提案实施（分支即授权）：radarSVG 顶点计算（speaking.js）/micNorm（miccheck.js）/asmMaxWeighted（assessment.js）/recWhy+recFallbackMsg（main.js）等内联纯函数提取为模块级导出 → 补 node:test 用例——前端测试覆盖扩展。

## 需求分析

- **目标**：4 处内联纯函数提取导出 + node:test 用例（每函数 ≥5 例）；提取为纯重构（行为零变化，既有用例零改动通过）
- **改动点**：frontend/js/views/speaking.js、miccheck.js、assessment.js、main.js（提取为 export 或移入可导出位置——各文件现状决定最小方案）+ frontend/tests/ 新增对应 .test.mjs
- **涉及数据**：纯函数输入输出

## 方案（已确认）

- **实现思路**（夜间章程代行确认，TASK-0099 D-6 提案）：提取时保持函数体逐字不动（只加 export/移位置）；若某函数与 DOM 强耦合提取代价大 → 如实报告跳过；提取后既有调用点改为引用导出（行为等价验证：全量 Python 回归 + 既有 node:test 零改动通过）
- **改动点清单**：上述 4 文件 + tests 新增
- **风险与限制**：main.js 的 recWhy/recFallbackMsg 在全局挂载文件中——提取到独立模块后 main.js import 回来（window 挂载保持）
- **用户确认日期**：2026-11-22（分支即授权）

## 子任务

- [ ] 实现 4 函数提取 + 导出 + 调用点更新（实现者）
- [ ] 新增测试 4 个 .test.mjs（每函数 ≥5 例）
- [ ] 父复核全绿（既有 node:test 零改动 + Python 回归）
- [x] worktree 提交（85bc53b）+ 集成 main——**blocked**：主工作区 french-learner 并行现场大量未提交（backend 全线+frontend），merge Aborting；待收口后集成

## 验收标准

- [ ] node --test 全绿（既有 132 + 新增 ≥20）
- [ ] Python 全量回归不受影响
- [ ] 提取为纯重构（既有 node:test 零改动通过验证）

## 变更记录

- 2026-11-22 创建（领号 next_id 99→100——**里程碑：第 100 个任务**，worktree pure-extract）
- 2026-11-22 提取完成：4 函数（radarPoint/micNorm/asmMaxWeighted 导出 + recWhy/recFallbackMsg → recFeedback.js）+ 40 例新测试 = 172 绿（既有 132 零改动）；实现者消耗约 158.3 万 tokens；红线偏离披露：sw.js SHELL_JS 登记 recFeedback.js（契约测试强制，合理）
- 2026-11-22 **集成 blocked**：主工作区 french-learner 并行会话大量未提交（backend 全线+frontend）——merge Aborting；worktree/分支保留待集成
