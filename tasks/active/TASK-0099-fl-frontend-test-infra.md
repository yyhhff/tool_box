# TASK-0099 french-learner 前端测试基建（零构建 node:test）

- **状态**：进行中
- **优先级**：中高
- **项目**：french-learner
- **创建日期**：2026-11-22
- **完成日期**：

## 原始需求

深度补货：french-learner 前端目前零自动化测试（仅静态自测）——补零构建测试基建（node:test 原生，Node 24 已装），覆盖可抽取的纯函数。

## 需求分析

- **目标**：frontend/js 可纯测的函数回归护栏——radarSVG 坐标计算（speaking.js）/ normalize_words（pron_coach.py 有 JS 侧对应？侦察确认）/ 词归一化（pron.js pronKey）/ mGo 视图切换逻辑（main.js）等
- **改动点**：frontend/tests/*.test.mjs（node:test）+ package.json（如需 test script——零构建原则：package.json 可新建仅含 scripts，无依赖）
- **涉及数据**：纯函数输入输出，无 IO

## 方案（已确认）

- **实现思路**（夜间章程代行确认，分支即授权）：侦察哪些 JS 函数可脱离 DOM 纯测（ES modules import 即用；DOM 依赖的跳过）——node:test + node:assert；纯函数有副作用耦合的如实报告（前端纯函数化是后续重构方向）
- **改动点清单**：frontend/tests/ 新增 .test.mjs 若干 + package.json（scripts.test）
- **风险与限制**：ES modules 在 node 下 import 视图文件会触发 DOM 引用（document/window）→ **只测纯函数或 DOM 无关模块**；不可纯测的如实报告
- **用户确认日期**：2026-11-22（分支即授权）

## 子任务

- [ ] 侦察可纯测函数清单（实现者兼）
- [ ] 测试基建 + 纯函数用例
- [ ] 父复核全绿
- [ ] french-learner 提交 + 归档

## 验收标准

- [ ] node --test 全绿
- [ ] Python 全量回归不受影响
- [ ] 不可纯测清单如实报告

## 变更记录

- 2026-11-22 创建（领号 next_id 98→99；**计数器回退事故**：误写 95，校准修正 99——领号前校准条款再次生效实证）
