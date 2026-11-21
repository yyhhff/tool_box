# TASK-0096 next_id 领号原子化工具（文件锁根治重号）

- **状态**：进行中
- **优先级**：中高
- **项目**：tool_box 全局
- **创建日期**：2026-11-22
- **完成日期**：

## 原始需求

MASTER_PLAN 风险 5"领号计数器非原子，根治需文件锁，另行立项"→ 授权升级（分支即授权）转实施。实证重号 4 次：0051/0052/0056/0070（0070 与 annual_report_reader 重号，2026-11-21 改号 0087）。

## 需求分析

- **目标**：提供原子领号工具，杜绝并行会话重号；AGENTS.md 领号流程更新为提案（夜班无权改 AGENTS.md，提案留用户）
- **改动点**：scripts/claim_id.py（新工具）+ tests（tool_box 根无测试基建——脚本自带自测模式）+ 任务文件记录使用说明
- **涉及数据**：tasks/next_id.txt（读写不变）；锁文件 tasks/.claim_id.lock（临时，gitignore）

## 方案（已确认）

- **实现思路**（夜间章程代行确认）：
  1. `scripts/claim_id.py [--task-file <名>]`：msvcrt/portalocker 式锁——Windows 用 `os.open(lock, O_CREAT|O_EXCL)` 独占创建锁文件 → 读 next_id → +1 写回 → 释放（删锁文件）；锁竞争时重试（100ms × 50 次 = 5s）后失败退出非零
  2. 零依赖（标准库 os/time）；领号成功输出新号；--task-file 参数把领号动作与任务文件名绑定写入锁元数据（审计）
  3. 崩溃恢复：锁文件带 PID/时间戳，超过 60s 的陈旧锁视为崩溃遗留自动清除
  4. **AGENTS.md 修订提案**（不实施）：第 4 步领号命令改为 `python scripts/claim_id.py --task-file <名>`——写入任务文件"提案"节留用户
- **改动点清单**：scripts/claim_id.py（新）+ .gitignore（锁文件）+ tests/test_claim_id.py（若可行）
- **风险与限制**：Windows O_EXCL 原子性可靠；AGENTS.md 更新必须用户白天确认

## 子任务

- [ ] 实现 claim_id.py + 自测（并发领号模拟）
- [ ] AGENTS.md 修订提案写入任务文件
- [ ] 父复核 + 提交 + 归档

## 验收标准

- [ ] 并发领号模拟（2 进程同时领）不重号
- [ ] 零依赖标准库；陈旧锁自动恢复
- [ ] AGENTS.md 修订提案就绪

## 变更记录

- 2026-11-22 创建（领号 next_id 95→96；NB-A2 blocked 勘误后主活切换）
