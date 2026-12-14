# TASK-0152 切号迁移改为共享可见（两个账号都能看到同一批任务）

- **状态**：待真机验收（开发完成、自测通过；真机切号未做）
- **优先级**：高
- **项目**：tools/workbuddy-multi-account
- **创建日期**：2026-12-14
- **完成日期**：2026-12-14（开发+自测）

## 原始需求

用户：「那怎么修复」——切到第二个账号后侧边栏空白，期望"两个账号都能看到同一批任务"。用户纠正：之前确实可以（历史备份证实迁移一直在工作）。经只读调研定位根因后，用户裁决：按"共享可见"方案修复，只改工具代码，不碰当前私有数据，真机验证另安排窗口。

## 需求分析

- **目标**：切号迁移后，两个账号侧栏都能看到同一批被共享的任务。
- **改动点**（引用项目地图 `docs/project_content.md`）：`tools/workbuddy-multi-account/`
  - `services/task_snapshot_service.py`
  - `api/accounts.py`（如需透传开关）
  - `tests/test_task_snapshot.py`
  - `README.md`、`docs/project_content.md`、`docs/lessons.md`
- **涉及数据**（引用数据地图 `docs/data_content.md`）：客户端私有 `~/.workbuddy/workbuddy.db` 的 `sessions` 表（本轮**只读**，不改真实数据）；单测用 temp db。

### 调研实证（2026-12-14 只读，推翻历史结论）

| 事实 | 证据 |
|------|------|
| 侧栏权威列表读本地 sqlite，非纯云端 | 5.13.1 app.asar `main/node.js visibleRows()`：`FROM sessions WHERE transport='local' AND (user_id=? OR user_id='')`；TASK-0056「纯云端覆盖」结论需修正 |
| `user_id=''` 的会话对所有账号可见 | 同上 SQL 的 `OR user_id=''` 分支 |
| 迁移一直是"移动"语义（UPDATE user_id=目标，源丢失） | `copy_sessions_user_id()` 第 223 行；94 组历史备份 local 数成对镜像翻转（3773 local 67↔3、76↔11）证实用户"之前可以"属实 |
| 原始需求其实是"复制"（源保留） | TASK-0037 用户裁决原文：「机制 = 复制（源账号保留）」——实现走偏成移动 |
| 当前 UI 空白是状态问题非代码坏 | 当前 `849f local=84 / 3773 local=3`，最后一次切号切回主账号，任务被搬走 |
| 云端只读 GET `/v2/as/conversations/` 返回 200，9 条全属 849f | 本地 local 路径才是主路径，云端不影响结论 |

## 方案（已确认，2026-12-14）

> 用户在会话中确认「按共享可见来，直接领号开工」。

- **实现思路**：把 sessions 归属写入从"移动"（`user_id=目标`）改为"共享"（`user_id=''`）。侧栏 SQL 的 `OR user_id=''` 使所有账号都能看到。快照层 merge 不动（本就是复制、源保留）。保留 `UPDATE ... WHERE user_id=源 AND id IN(...)` 防串号与失败回滚（TASK-0107 教训）。
- **改动点清单**：
  - `services/task_snapshot_service.py`：`copy_sessions_user_id()` 支持共享模式（写入 `''` 而非 dst_uid），`migrate_tasks()` 调用处传入；保留函数签名兼容。
  - `api/accounts.py`：`_merge_tasks_after_kill` 如需开关则透传（默认共享）。
  - `tests/test_task_snapshot.py`：新增用例——共享后两 uid 都能命中可见查询、源不被清空、`user_id=''` 幂等、防串号、失败回滚。
  - `README.md`：更新日志 + "共享可见"语义与风险说明。
  - `docs/project_content.md` 索引行、`docs/lessons.md` 经验（含"先翻备份还原时间序列，别用旧文档否定亲历"）。
- **风险与限制**：
  - `user_id=''` 全局可见：所有账号（含未来新增账号）都能看到被共享任务，账号隔离弱化。
  - 共享后不可单账号隐藏（除非再改代码回修数据）。
  - 真机未验证：侧栏是否真渲染空 uid 会话、客户端会不会重新归属，需真机确认。
  - 必须重启 8010 服务生效；不改凭据格式、token 不落盘。
- **用户确认日期**：2026-12-14

## 子任务

- [x] 子任务 1：领号 TASK-0152（处理 next_id 滞后竞态）、建任务文件、登记看板、独立提交
- [x] 子任务 2：改 `copy_sessions_user_id()` + `migrate_tasks()` 共享模式
- [x] 子任务 3：新增单测（两账号可见性断言，temp db 不碰真实私有数据）并跑通
- [x] 子任务 4：重启 8010 服务使新代码生效
- [x] 子任务 5：归档 + 更新地图/经验/工作日志 + 提醒 Git（真机验证留用户窗口）

## 验收标准

> 三态：`[x]` 真机验收通过 / `[~]` 开发完成或自测通过、待真机 / `[ ]` 未完成。

- [~] 验收 1：单测全绿 56/56（原 47 + 新增 9 例共享模式），`copy_sessions_user_id` 共享模式写入 `user_id=''`（自测通过）
- [~] 验收 2：temp db 跑客户端真实 SQL 证明"两 uid 都能命中 `transport='local' AND (user_id=? OR user_id='')`"（自测通过）
- [~] 验收 3：默认三参调用仍移动（兼容旧用例）、幂等、防串号、会话写入失败回滚均有用例覆盖（自测通过）
- [~] 验收 4：4 个核心模块 `py_compile` 通过（自测通过）
- [~] 验收 5：服务重启后 PID 11344、健康 200、账号列表 2、状态探测 success=True、日志无 HELPER_PROTOCOL（自测通过）
- [ ] 验收 6：真机切号后两账号侧栏都显示共享任务（待用户安排停机窗口，真机未做不得勾 `[x]`）

### 实测补充（2026-12-14）

- 真实 db 本轮**完全未改动**：`user_id=''` 行数 0，归属仍 3773 local=3 / 849f local=84（与开工前一致）——守"只改工具代码/不碰私有数据"授权。
- `dry_run(849f→3773)` = unchanged 73/73、will_add=0，契约不变。
- 服务用项目 venv（`data/cache/toolbox-venv`）重启，未用裸 python（遵循 PATH 污染教训）。

### 已检查的兜底/降级路径

- `client_process_names()` 返回 5.13.1 双进程名、运行时定位 `versions\5.13.1\WorkBuddy-app.exe`（只读实测通过）
- TASK-0107 的"会话写入失败→回滚快照"与"客户端未退干净→跳过迁移"逻辑在共享模式下必须保留（单测覆盖）
- `dry_run` 不写任何文件的契约保持

## 变更记录

- 2026-12-14 创建；根因经只读实证锁定（侧栏读本地 sessions、迁移是移动语义、user_id='' 全局可见）；领号时处理 next_id 滞后竞态（0151 已被占用，取 0152）。
