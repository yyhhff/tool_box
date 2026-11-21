# TASK-0098 french-learner 缺陷卫生批 2（游标加锁/冗余捕获/契约对齐）

- **状态**：已完成（自测通过：516/516 绿含 20 线程并发新用例；已合并 main；worktree/分支已清理）
- **优先级**：中
- **项目**：french-learner
- **创建日期**：2026-11-22
- **完成日期**：2026-11-22

## 原始需求

NB-A6 缺陷清单剩余可直修项打包（TASK-0076/0082/0083 记录项；分支即授权）。

## 修复清单（3 项）

| # | 缺陷 | 修复设计 |
|---|------|----------|
| 1 | `_reply_cursor` 模块级共享游标无锁（TASK-0076 并发观察项） | 加 `threading.Lock` 包裹游标轮转读写（行为不变，仅互斥） |
| 2 | pronunciation.py:110 `except (OSError, ValueError, json.JSONDecodeError)` 冗余（JSONDecodeError 是 ValueError 子类） | 收窄为 `(OSError, ValueError)`（行为不变，卫生） |
| 3 | ARCHITECTURE_EXAM.md §1 契约与实现命名不符（public_papers vs list_papers 等，TASK-0082 记录） | **契约文档修订对齐实现**（文档级，函数名/落库位置描述更正 + 注明修订依据 TASK-0082/0098） |

**不做**：recast_of 空串语义、weak_skill 空作答语义（产品决策）。

## 子任务

- [x] 实现 3 项 + 用例同步（实现者：游标加锁 20 线程三重断言/异常收窄/EXAM 契约对齐；父收口发现漏暂存 test_ai.py 已补交 c7005ed——教训：收口 add 需含测试文件全路径）
- [x] 父复核全绿（worktree 516 + 主工作区 516 双确认）
- [x] worktree 提交（5b10d25 + c7005ed）+ 集成 main + 归档记录

## 验收标准

- [ ] 全量回归全绿（515+）
- [ ] 游标加锁后行为不变（既有用例零改动通过）
- [ ] 契约文档与实现逐字对齐

## 变更记录

- 2026-11-22 创建（领号 next_id 97→98，提交 ee3e374）
- 2026-11-22 三项完成：游标加锁（20 线程并发零丢失更新）/异常收窄/EXAM 契约对齐；516/516 绿；实现者消耗约 90.1 万 tokens；**父收口发现实现者漏暂存 test_ai.py 并发用例——补交修正（教训：验收 add 必须逐文件核对 numstat 与报告一致）**
