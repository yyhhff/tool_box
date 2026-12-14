# TASK-0158 修复 5.13.1 凭据路径迁移导致切号失效 / SAME_ACCOUNT

- **状态**：待真机验收
- **优先级**：高
- **项目**：tools/workbuddy-multi-account
- **创建日期**：2026-12-14
- **完成日期**：

## 原始需求

> @image#1 专注解决这个问题，在开发双开和今天workbuddy更新前功能是正常的

面板点「设为客户端登录」切到 my-work 后提示：`已将客户端登录切换为 my-work（客户端已重启）· 任务迁移失败：SAME_ACCOUNT（原数据未改动）`。

## 需求分析

- **目标**：切号能真正切换客户端登录账号，任务迁移不再误判 SAME_ACCOUNT。
- **改动点**（引用项目地图 `docs/project_content.md` 工具行）：
  - `tools/workbuddy-multi-account/services/workbuddy_client.py`（`find_auth_file()` 路径候选）
  - `tools/workbuddy-multi-account/services/account_service.py`（无凭据时回退构造）
  - `tools/workbuddy-multi-account/static/index.html`（SAME_ACCOUNT 提示语义）
  - `tools/workbuddy-multi-account/tests/`（路径优先级回归）
- **涉及数据**（引用数据地图 `docs/data_content.md`）：
  - 客户端凭据文件：`~/.workbuddy/auth/workbuddy-desktop.info`（5.13.1 新路径）
  - 弃用旧路径：`%LOCALAPPDATA%\CodeBuddyExtension\Data\Public\auth\workbuddy-desktop.info`
  - 迁移标记：`~/.workbuddy/auth/workbuddy-desktop.info.migrated`
  - 凭据快照 `tools/workbuddy-multi-account/credentials/<account_id>.info`（不动）
  - 双开隔离凭据 `data/cache/workbuddy-second-config/auth/workbuddy-desktop.info`（不动）

### 只读诊断铁证（2026-12-14 23:36）

- `.migrated` = `{"version":1,"result":"copied","migratedAt":"2026-12-13T15:20:04.769Z","appVersion":"5.13.1"}`：升级时把旧路径凭据复制到 `<configDir>/auth/` 后弃用旧路径。
- 主窗口 userData 实测 `C:\Users\Karen\.workbuddy\app` → configDir `~/.workbuddy` → authDir `~/.workbuddy/auth`；`observation.json` 活跃 userId = `3773931e…`（my-second）。
- `find_auth_file()` 仍返回旧路径：其 uid = `849f…`（my-work），文件 12064B 与 my-work 快照同大小、mtime 23:34:38 正是本次切号工具写回的；新路径 uid = `3773…`、mtime 23:34:32 为客户端真实登录态。
- 后果：回调把旧路径残留的 849f 当"当前登录账号"，与目标 my-work 相同 → SAME_ACCOUNT；写回凭据也写旧路径 → 客户端没切号。双开开发只是让两份 auth 并存放大暴露，非代码引入之错。

## 方案（已确认）

> 用户 2026-12-14 确认：按方案开工（含重启 8010 服务，不切号、不动客户端）；真机切号授权已给，但由用户自行点面板触发，避免中断当前会话。

- **实现思路**：`find_auth_file()` 候选顺序 `WORKBUDDY_AUTH_FILE` 覆盖 → `~/.workbuddy/auth/workbuddy-desktop.info`（5.13+ 主实例默认，不受双开隔离 env 影响）→ `WORKBUDDY_CONFIG_DIR`/`CODEBUDDY_CONFIG_DIR` 指定路径 → 旧 `%LOCALAPPDATA%` 路径（兼容 <5.13）→ macOS；返回首个存在者。`account_service` 在文件不存在时的构造回退复用同一默认路径函数。前端把 SAME_ACCOUNT 当幂等态正常提示，不报红。
- **改动点清单**：
  - `services/workbuddy_client.py`：新增 `AUTH_REL`（configDir 相对）、`default_auth_file()`、重构 `find_auth_file()`；保留 `AUTH_BASENAME` 旧相对路径常量。
  - `services/account_service.py`：回退构造改调 `default_auth_file()`。
  - `static/index.html`：SAME_ACCOUNT 提示改正常语义。
  - `tests/test_workbuddy_client.py`（或追加既有测试）：路径优先级、env 覆盖、旧路径兜底、隔离 configDir 不被误读。
  - 文档：README 更新日志 + 两地图索引行 + lessons/当日日志。
- **风险与限制**：仅改路径解析，不改凭据内容、不动客户端私有数据；旧路径残留文件不删除（避免不可逆）。真机切号会强杀重启客户端、中断会话，本任务不主动触发。
- **用户确认日期**：2026-12-14

## 子任务

- [x] 1. 领号登记（计数器→159，独立提交 15aa194）
- [x] 2. `find_auth_file()` / `default_auth_file()` + `account_service` 回退构造
- [x] 3. 前端 SAME_ACCOUNT 提示语义
- [x] 4. 单测补齐 + 全套 98/98 绿 + `/health`/账号列表核验
- [x] 5. 重启 8010 服务（不切号，旧 PID 18932→8256）+ 只读核对新旧路径 uid
- [x] 6. 收尾归档：README/两地图/lessons/日志/看板/精确暂存提交

## 验收标准

> 修复类任务：须逐项闭环原缺陷清单，并列出已检查的兜底/降级路径。

- [~] 1. `find_auth_file()` 在主实例环境返回 `~/.workbuddy/auth/workbuddy-desktop.info`（uid=3773），而非旧路径（uid=849f）。只读实测通过。
- [~] 2. 新路径缺失时回退旧 `%LOCALAPPDATA%` 路径；`WORKBUDDY_AUTH_FILE` 覆盖仍最高优先；`WORKBUDDY_CONFIG_DIR` 指向双开隔离目录时仍优先主实例默认路径；见 `.migrated` 标记则禁用旧路径兜底。8 例单测覆盖全部降级路径。
- [~] 3. 单测全套 98/98 绿（项目 venv），新增 `tests/test_workbuddy_client.py` 8 例；py_compile 过；`/health` 200、账号列表 2 账号正常。
- [~] 4. 8010 已用新代码重启（PID 8256，23:42:55），客户端 6 进程全程未变；真实环境路径解析 uid 与 `observation.json` 活跃账号一致。
- [ ] 5. 真机点「设为客户端登录」切换生效 + 任务迁移不再误报 SAME_ACCOUNT（用户自行点，未做不勾 `[x]`）。

## 变更记录

- 2026-12-14 创建；根因由 `.migrated` 标记 + 两路径 uid/mtime/size 三方实证锁定，不再归因于双开代码或云端限制。
- 偏差：首版用 `endswith(AUTH_REL)` 过滤候选，旧路径尾部同样匹配导致 3 例失败；改为 new/legacy 两组分别构造，标记存在时只拼 new 组。
