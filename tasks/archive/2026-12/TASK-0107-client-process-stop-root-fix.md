# TASK-0107 切号迁移根因修复：客户端进程名漏改 + 会话写入静默失败

- **状态**：待真机验收（开发完成、自测通过；真机切号未做）
- **优先级**：高
- **项目**：workbuddy-multi-account
- **创建日期**：2026-12-07
- **完成日期**：2026-12-07（开发+自测）

## 原始需求

用户：「目前快照和会话同步出问题了，全面检查，重点看软件更新带来的路径变化」→ 检查后用户：「评估方案并安全修复」。

## 需求分析

- **目标**：修复切号迁移"快照写了、会话归属没改"的不一致；根因是客户端 5.12+ 真进程名变为 `WorkBuddy-app.exe`，而 `stop_client()` 仍只 kill `WorkBuddy.exe`。
- **改动点**（引用项目地图 `docs/project_content.md`）：`tools/workbuddy-multi-account/` 的 `services/account_service.py`、`services/task_snapshot_service.py`、`tests/`、README.md。
- **涉及数据**（引用数据地图 `docs/data_content.md`）：客户端私有 `~/.workbuddy/<uid>/sidebar-list-snapshot.json`、`~/.workbuddy/workbuddy.db`（本次**只读检查，不写入**）；工具侧 `data/cache/workbuddy-multi-account/snapshots/` 备份只读。

### 检查结论（2026-12-07 全面检查）

| 检查项 | 结果 |
|---|---|
| 安装根/版本 | `G:\WorkBuddy` 5.12.3（内部 37.10.3-43），未升级 |
| 快照路径 | `~/.workbuddy/<uid>/sidebar-list-snapshot.json`，与客户端包内 `resolveUidShardPath(root, uid, ae)` 一致 |
| 客户端快照校验 | `snapshotItemFailures` 要求 transport/kind/lastActivityAt 等，现有 51 条全部合规，version=3 在新版接受集合 `[3,4]` 内 |
| 会话库路径 | `~/.workbuddy/workbuddy.db`，WAL，sessions 表 83 条（3773931e=65 / 849f279b=18） |
| 凭据路径 | `LOCALAPPDATA\CodeBuddyExtension\Data\Public\auth\workbuddy-desktop.info`，`find_auth_file()` 命中 |
| **路径是否漂移** | **否，全部一致** |
| 实际故障 | 两个 uid 快照完全相同（51 条全属 3773931e）；849f279b 的 18 条会话一条未进快照 |
| 根因 | `stop_client()` 只 `taskkill /IM WorkBuddy.exe`，真进程 `WorkBuddy-app.exe`（实测 6 个存活）未退出 → WAL 锁 → `copy_sessions_user_id()` 的 `OperationalError` 被吞返回 0 → 快照仍写入并报 ok=True |

## 方案（已确认，经评估收紧）

> 用户 2026-12-07 确认「评估方案并安全修复」。评估后**砍掉"回修现状数据"**，只修代码逻辑。

- **实现思路**：
  1. 进程名统一从运行时解析结果推导，不再硬编码单一名称；`stop_client()` 覆盖启动壳 + 版本目录真二进制两种进程名，并轮询确认全部退出。
  2. `stop_client()` 返回"是否全部退出"；失败时**跳过迁移**并明确记因，不再在 db 仍被占用时写快照。
  3. `copy_sessions_user_id()` 不再吞 `sqlite3.Error` 返回 0，改为抛出；`migrate_tasks()` 已有回滚逻辑接管（先写快照 → 会话失败 → 回滚目标快照 → ok=False）。
  4. 迁移摘要透传 `sessions_updated`，前端能区分"快照成功/会话失败"。
- **改动点清单**：
  - `tools/workbuddy-multi-account/services/account_service.py`
  - `tools/workbuddy-multi-account/services/task_snapshot_service.py`
  - `tools/workbuddy-multi-account/tests/test_account_service.py`（新增 stop_client 用例）
  - `tools/workbuddy-multi-account/tests/test_task_snapshot.py`（新增会话写入失败回滚用例）
  - `tools/workbuddy-multi-account/README.md`（已知限制 + 版本记录）
  - `docs/lessons.md`（通用经验）
- **明确不做**：不回写客户端私有快照/会话库、不修 51 条归属、不真机切号、不重启 8010 服务。
- **风险与限制**：
  - 云端权威列表仍会覆盖本地 seed（TASK-0056 结论），本修复不承诺"最近列表持久可见"，只解决本地快照与会话库不一致。
  - 强杀客户端进程必须等真进程全退出；本机实测 6 个 `WorkBuddy-app.exe`，真机切号会中断当前会话。
  - 服务进程 PID 21760 自 2026-12-06 起运行，代码改动需重启 8010 才生效；本次不重启，留待用户真机验收。
- **用户确认日期**：2026-12-07

## 子任务

- [x] 1. 进程名解析收口 + `stop_client()` 覆盖双进程名并校验退出
- [x] 2. `stop_client()` 失败时跳过迁移、明确记因
- [x] 3. 会话写入异常不再吞，`migrate_tasks()` 回滚快照并返回 ok=False
- [x] 4. 补单测：stop_client 双进程名 / 会话写入失败回滚 / 摘要透传
- [x] 5. README + lessons + 地图 + 看板归档

## 验收标准

> 三态：`[x]` 真机验收通过 / `[~]` 开发完成或自测通过、待真机 / `[ ]` 未完成。

- [~] 全量单测通过：47/47 OK（原 39 + 新增 8），无回归
- [~] `py_compile` 四个改动模块通过
- [~] 静态验证：`find_runtime()` 真机解析 `G:\WorkBuddy\versions\5.12.3\WorkBuddy-app.exe`、`find_runtime(for_launch=True)` 解析顶层壳，`client_process_names()` 返回两个进程名
- [~] 单测验证：会话库写入抛 `OperationalError` 时目标快照逐字节回滚、`ok=False`、`error` 非空；异常不再被吞成 0
- [~] 全程未写入客户端私有数据：本次改动只落到工具代码/文档，未执行切号、未调用迁移写入路径
- [ ] 真机切号后确认迁移摘要不再出现"快照成功 / 会话 0 行"，且 `CLIENT_NOT_STOPPED` 提示可见（**未做**：会强杀 6 个客户端进程并中断用户当前会话；需用户自行安排停机窗口，且需先重启 8010 服务使新代码生效）

### 已检查的兜底/降级路径

- `find_runtime()` 抛 `AuthHelperError`（找不到运行时）→ `client_process_names()` 退回已知名称，测试覆盖
- `stop_client()` 超时仍有进程 → 返回 False → `activate_account` 跳过迁移，测试覆盖
- `copy_sessions_user_id()` 抛 sqlite 异常 → `migrate_tasks` 回滚快照并 `ok=False`，测试覆盖
- 前端三条分支（成功带 `sessions_updated`、失败带 error、跳过带 `CLIENT_NOT_STOPPED`）均已接通

## 变更记录

- 2026-12-07 创建。评估后砍掉"回修现状数据"，理由见方案节。
- 2026-12-07 额外补前端：原 `attempted:false` 的跳过原因不显示，用户会误以为迁移成功，故加 `CLIENT_NOT_STOPPED` 提示与 `sessions_updated` 条数。
- 2026-12-07 归档：真机切号未做，保留待验收项，不开 `[x]`。
