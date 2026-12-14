# TASK-0153 双开 WorkBuddy：两个独立窗口各登不同账号同时在线

- **状态**：进行中
- **优先级**：中
- **项目**：tools/workbuddy-multi-account
- **创建日期**：2026-12-14
- **完成日期**：

## 原始需求

用户："双开workbuddy，不同账号一起跑"。经 AskUserQuestion 锁定：
- **目标**：两个独立窗口各登各的号、互不干扰、同时在线（不是"两账号任务同时可见"，也不是"两账号同时跑自动化"）。
- **授权范围**：先只读调研出方案，不动进程不改数据；方案确认后动手实现脚本，真机双开验证留用户安排窗口。

## 需求分析

- **目标**：通过启动配置实现 WorkBuddy 5.13.1 双开，两进程各用独立 configDir，分别登录 849f / 3773 两个账号，同时在线。
- **改动点**（引用项目地图 `docs/project_content.md`）：
  - `tools/workbuddy-multi-account/` 新增双开启动脚本 + README 章节
  - `docs/project_content.md` 工具索引行补双开入口指针
- **涉及数据**（引用数据地图 `docs/data_content.md`）：
  - 不改动任何既有数据文件；第二实例使用独立 configDir（新目录，gitignore 覆盖或置于 data/cache/）

## 方案（已确认）

> 2026-12-14 会话提交方案，用户当日确认。

- **实现思路**：
  - 客户端 5.13.1 单实例锁 `requestSingleInstanceLock()` 无自定义 key、按 userData 隔离；userData = `WORKBUDDY_USER_DATA_DIR` || `join(configDir,"app")`，configDir 取 `WORKBUDDY_CONFIG_DIR` / `CODEBUDDY_CONFIG_DIR` || `~/.workbuddy`。命令行 `--user-data-dir` 会被 setPath 覆盖，无效。
  - 登录凭据 = `join(authDir, "<auth-id>.info")`，authDir 基于 configDir；支持 `CODEBUDDY_AUTH_FILE_PATH` 直接指定。单实例内 `switchAccount()` 覆盖同一 session（单账号），故**双开必须两个进程 + 两份 configDir**。
  - `workbuddy.db` / clipboard-images / crashpad 随 configDir 隔离；deeplink、OS 剪贴板共享。
  - 写启动脚本：用**干净 env**（剔除 `CODEBUDDY_MCP_CONFIG`、`CODEBUDDY_DOCUMENT_IPC_ADDRESS`、`PAC`、token 类变量，防跨账号串号）设置独立 `WORKBUDDY_CONFIG_DIR`，启动 `G:\WorkBuddy\versions\5.13.1\WorkBuddy-app.exe`。第二窗口手动登录另一账号。不改客户端本体。
- **改动点清单**：
  - 新增 `tools/workbuddy-multi-account/start_second_instance.bat`（干净 env + 独立 configDir）
  - `tools/workbuddy-multi-account/README.md` 新增"双开不同账号"章节（用法、只读自检、与多账号工具的兼容边界）
  - `docs/project_content.md` 工具索引行补双开入口指针
- **风险与限制**：
  - **env 继承头号风险**：第二实例若继承本 shell 的 `CODEBUDDY_MCP_CONFIG`（含 52933 Bearer）/DOCUMENT/PAC 变量会跨账号串号 → 脚本必须清洗并验证。
  - **多账号工具只服务默认账号**：`find_auth_file()` 固定读两处全局凭据、不认 `CODEBUDDY_AUTH_FILE_PATH`，双开后只认默认 configDir 那个号；`stop_client()` 全杀 WorkBuddy-app.exe 会误杀双开实例 → 双开期间停用工具切号/重启类操作。
  - deeplink / 系统剪贴板共享，属可接受小不便。
  - 静态逆向结论，无真机实跑；能否登录两号、端口是否撞车需真机确认。
- **用户确认日期**：2026-12-14

## 子任务

- [x] 子任务 1：领号 TASK-0153（核对竞态）、建任务文件、登记看板、独立提交
- [x] 子任务 2：写 `start_second_instance.bat`（干净 env + 独立 configDir + 可执行文件路径自动定位）
- [x] 子任务 3：只读自检设计（ASCII 检查 + --dry-run 实跑 + env 清洗语义探针，均未启动真实客户端）
- [ ] 子任务 4：README 章节 + 地图索引行更新
- [ ] 子任务 5：归档 + 经验沉淀 + 工作日志 + 提醒 Git（真机双开验证留用户窗口）

## 验收标准

> 每条验收标注状态：`[x]` 已完成并真机验收 / `[~]` 开发完成或自测通过、待真机 / `[ ]` 未完成。真机未验不得勾 `[x]`。

- [~] 验收 1：脚本 static 检查——设置独立 `WORKBUDDY_CONFIG_DIR`、剔除敏感 env、定位到 `WorkBuddy-app.exe`（`[~]` 自测：ASCII 0 非 ASCII 字节、dry-run 解析出 5.13.1 真二进制与隔离 configDir）
- [~] 验收 2：env 清洗验证——脚本启动的实例不继承 `CODEBUDDY_MCP_CONFIG` / `CODEBUDDY_DOCUMENT_IPC_ADDRESS` 等（`[~]` 自测：echo 探针 BEFORE 有值 / AFTER 全空）
- [~] 验收 3：bundle 铁证复核——单实例锁按 userData、凭据随 configDir、db 随 configDir（已完成，`[~]`）
- [ ] 验收 4：README 双开章节 + 地图索引行到位（`[~]` 自测）
- [ ] 验收 5：真机双开——两进程并存、各登不同 uid、两窗口显示各自任务、8010/52933 不受影响（`[ ]` 待用户安排窗口，真机未做不得勾 `[x]`）

## 变更记录

- 2026-12-14 创建；多角色只读调研（架构师逆向 bundle + 运维评估运行时冲突）后收口方案，用户确认。
