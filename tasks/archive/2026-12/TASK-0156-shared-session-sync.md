# TASK-0156 双开两账号共享任务列表（sessions 双向同步）

- **状态**：待真机验收（开发完成、自测通过；真机两窗口侧栏一致性未做）
- **优先级**：中
- **项目**：tools/workbuddy-multi-account
- **创建日期**：2026-12-14
- **完成日期**：

## 原始需求

用户："第二账号任务列表为空，我需要两个账号共享任务列表"。

## 需求分析

- **目标**：双开的两个 WorkBuddy 实例（主 configDir `~/.workbuddy` + 第二 configDir `data/cache/workbuddy-second-config`）侧栏显示同一份 local 任务列表，任一侧新建任务另一侧可见。
- **根因（只读诊断确认 2026-12-14）**：第二 db 只有 14 条 `transport='cloud'` 会话、0 条 local；主 db 有 101 条（87 local / 14 cloud，其中 73 条 `user_id=''`）。客户端侧栏只查 `transport='local' AND (user_id=? OR user_id='')`，故第二窗口侧栏空。TASK-0152 的共享可见只改主 db，双开 db 隔离导致无效。两 db 会话 id 交集 14（全是主 db 子集），零冲突，可安全合并。
- **改动点**（引用项目地图 `docs/project_content.md`）：
  - `tools/workbuddy-multi-account/services/session_sync_service.py`（新增）
  - `tools/workbuddy-multi-account/services/second_instance_service.py`（start 后触发同步）
  - `tools/workbuddy-multi-account/api/second_instance.py`（新增 sync-tasks 路由）
  - `tools/workbuddy-multi-account/server.py`（注册 + 定时同步）
  - `tools/workbuddy-multi-account/static/index.html`（面板按钮 + 自动同步）
  - `tools/workbuddy-multi-account/tests/test_session_sync.py`（新增单测）
- **涉及数据**（引用数据地图 `docs/data_content.md`）：
  - 主 `~/.workbuddy/workbuddy.db` 与第二 `data/cache/workbuddy-second-config/workbuddy.db` 的 `sessions` 表（只写 `user_id=''` 的 local 行；不动 cloud 行、不动 auth）
  - 写前备份到 `data/cache/workbuddy-multi-account/session-sync-backups/`

## 方案（已确认）

> 用户 2026-12-14 结构化提问拍板：双向持续同步 + 全部 local 任务。

- **实现思路**：
  - 同步服务：读源 db 的 `sessions` 中 `transport='local'` 行 → UPSERT 到目标 db，写入时 `user_id=''`（5.13+ 侧栏 `user_id=? OR user_id=''` 双账号可见）；不动 cloud 行、不动 auth、不改源行。幂等（按 id 冲突更新 user_id/标题/时间戳）。
  - 写前把目标 db（含 -wal/-shm）备份到带时间戳目录，失败可回滚。
  - 并发：第二窗口开着时 db 可能有 WAL；用短事务 + busy_timeout，避免长时间持锁；同步失败记录日志不抛给面板主流程。
  - 双向：主→第二、第二→主各跑一遍，合并两侧 local 并集。
  - 触发三处：① `second_instance.start()` 成功后自动同步一次；② `POST /api/second-instance/sync-tasks` 手动按钮；③ 面板状态刷新（15s）时若双开中运行则触发节流同步（最小间隔 30s，避免频繁写盘）。
- **改动点清单**：
  - 新增 `services/session_sync_service.py`、`tests/test_session_sync.py`
  - 改 `services/second_instance_service.py`、`api/second_instance.py`、`server.py`、`static/index.html`
  - 更新 README（v1.10.0）、两张地图索引行、看板、工作日志、经验库
- **风险与限制**：
  - 两个 db 由两个独立客户端进程持有，跨进程写 sessions 可能被客户端内存态覆盖或触发其 ListChange 回写；真机需验证侧栏确实刷新出来。若客户端只在启动时读库，则新任务要重启窗口才可见——如实标注。
  - `user_id=''` 是"所有账号可见"，第二窗口登任意 uid 都能看到全部 local 任务，账号间不再隔离任务列表（用户明确要共享）。
  - 只同步 `sessions` 元数据（侧栏列表），不搬运消息正文/工作区文件——点开旧任务的具体对话内容仍留在原窗口的 db。
  - 真机同步需用户窗口验证（我不代登/代点真实窗口）。
- **用户确认日期**：2026-12-14

## 子任务

- [x] 子任务 1：领号登记（TASK-0156，计数器 156→157）
- [x] 子任务 2：后端 `session_sync_service.py`（双向 UPSERT + 备份 + WAL + 节流）
- [x] 子任务 3：接入 start 自动同步 / API 路由 / server 定时 / 面板按钮
- [x] 子任务 4：单测（mock db，不碰真实客户端数据）
- [ ] 子任务 5：真机验收（用户窗口：第二窗口侧栏显示主任务、双向新增可见、8010 不受影响）——留用户窗口
- [x] 子任务 6：README + 两地图 + 收尾归档

## 验收标准

- [x] 验收 1：领号 156 且计数器写回 157、看板登记（`[~]` 自测）
- [x] 验收 2：单测全绿（项目 venv 6 例新测 + 全套 78/78），覆盖幂等/不误改 cloud/写前备份/user_id=''（`[~]` 自测）
- [x] 验收 3：`POST /api/second-instance/sync-tasks` 返回同步统计；start 后自动同步；30s 后台定时仅双开运行时触发（`[~]` mock/路由自测）
- [x] 验收 4：面板「同步任务」按钮到位、JS `node --check` 通过（`[~]` 静态）
- [ ] 验收 5：真机——两窗口侧栏显示同一份 local 任务列表、任一侧新建另一侧可见、主窗口与 8010/52933 不受影响（`[ ]` 待用户窗口，真机未做不得勾 `[x]`）
- [x] 验收 6：README v1.10.0 + 两地图索引行 + 任务归档 + 工作日志到位（`[~]` 自测）

## 变更记录

- 2026-12-14 创建；方案确认（双向持续同步 + 全部 local 任务），领号 156。
- 2026-12-14 实施完成：临时 db 冒烟抓到并修两处缺陷（f-string 内反斜杠语法错、INSERT 少传 user_id 值），之后 6 例新测 + 全套 78/78 绿；更新旧路由集合测试期望。真机两窗口侧栏一致性留用户窗口，验收 5 保持 `[ ]`。
