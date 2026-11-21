# TASK-0098 french-learner 缺陷卫生批 2（游标加锁/冗余捕获/契约对齐）

- **状态**：进行中
- **优先级**：中
- **项目**：french-learner
- **创建日期**：2026-11-22
- **完成日期**：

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

- [ ] 实现 3 项 + 用例同步（实现者）
- [ ] 父复核全绿
- [ ] worktree 提交 + 归档

## 验收标准

- [ ] 全量回归全绿（515+）
- [ ] 游标加锁后行为不变（既有用例零改动通过）
- [ ] 契约文档与实现逐字对齐

## 变更记录

- 2026-11-22 创建（领号 next_id 97→98）
