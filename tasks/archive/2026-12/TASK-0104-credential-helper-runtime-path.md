# TASK-0104 修复客户端升级后凭据助手 HELPER_PROTOCOL（运行时路径适配）

- **状态**：已完成（开发完成 + 自测通过 + 真机验收通过）
- **优先级**：高
- **项目**：tools/workbuddy-multi-account
- **创建日期**：2026-12-06
- **完成日期**：2026-12-06

## 原始需求

多账号登录工具出问题了，报错说返回无效结果，要检查客户端和版本。

## 需求分析

- **目标**：修复「客户端凭据助手返回无效结果，请检查客户端和工具版本」（`HELPER_PROTOCOL`），恢复添加账号 / 刷新凭据 / 签到链路。
- **改动点**（引用项目地图 `docs/project_content.md`）：
  - `tools/workbuddy-multi-account/services/auth_helper.py`：`find_runtime()` / `_registry_runtime()` 的运行时定位
  - `tools/workbuddy-multi-account/tests/`：新增单测
  - `tools/workbuddy-multi-account/README.md`：更新日志与排障说明
  - `docs/project_content.md`：工具索引行状态更新
- **涉及数据**（引用数据地图 `docs/data_content.md`）：无新增/变更数据文件；仅复用凭据快照 `credentials/<account_id>.info`（密文原样）与客户端凭据文件

## 方案（已确认）

- **实现思路**：根因是客户端 5.12.3 把 `G:\WorkBuddy\WorkBuddy.exe` 改成了启动壳（545KB，只打印 activation-log 后 fork，不执行 `-e` JS），真正的 Electron 二进制在 `G:\WorkBuddy\versions\<ver>\WorkBuddy-app.exe`（204MB，Electron 37.10.3）。实测该二进制执行同一 `AUTH_HELPER_JS` 可 probe 成功、真实凭据解密成功。故只在运行时定位层适配：优先发现 `versions/*/WorkBuddy-app.exe`，兜底旧版单体 exe，`WORKBUDDY_EXE` 仍最高优先；不改 JS 协议层、不改凭据格式。
- **改动点清单**：
  - `services/auth_helper.py`：`find_runtime()` 增加版本目录发现；`_registry_runtime()` 同步适配
  - `tests/test_auth_helper.py`：新增单测（mock 文件系统，不启动真实客户端）
  - `README.md`：更新日志 + 排障说明
  - `docs/project_content.md`：索引行状态
- **风险与限制**：客户端未来再改目录布局可能复发，`WORKBUDDY_EXE` 可兜底；必须重启 8010 服务才生效；明文 token 不落盘。
- **用户确认日期**：2026-12-06

## 子任务

- [x] 子任务 1：领号 TASK-0104、建任务文件、登记看板、独立提交
- [x] 子任务 2：改 `find_runtime()` / `_registry_runtime()` 版本目录发现逻辑
- [x] 子任务 3：新增 `tests/test_auth_helper.py` 单测并跑通
- [x] 子任务 4：运行时验证（probe + 真实凭据只读解密，不打印 token）
- [x] 子任务 5：重启 8010 服务 + 面板真机验收（添加账号 / 签到）
- [x] 子任务 6：归档 + 更新地图 + 经验沉淀 + 提醒 Git

## 验收标准

- [x] 验收 1：`find_runtime()` 返回 `G:\WorkBuddy\versions\5.12.3\WorkBuddy-app.exe`，`find_runtime(for_launch=True)` 返回顶层启动壳（真机）
- [x] 验收 2：`auth_helper.probe()` 返回 `electron: 37.10.3`（真机）
- [x] 验收 3：真实凭据 `decrypt_token()` 与 `load_session()` 成功、token 长度正常且明文未打印/未落盘（真机）
- [x] 验收 4：`python -m unittest discover -s tests -v` 39/39 全绿（含新增 9 例，`[~]` 自测通过）
- [x] 验收 5：服务重启（PID 24912）后 `/api/accounts/list`、`/api/accounts/{id}/status` 均 200 OK，日志无 HELPER_PROTOCOL；状态探测返回业务结果 login_required（token 本身过期，非解密失败）（真机）
- [x] 验收 6：旧版单体 exe 布局、`WORKBUDDY_EXE` 覆盖、多版本降序、无运行时报错等路径单测通过（`[~]` 自测通过）

## 变更记录

- 2026-12-06 创建；根因经运行时实测锁定（启动壳拦截 `-e`，真二进制可解密）
- 2026-12-06 实施：架构师/后端分工发现 `account_service.py:246` 重启 UI 也调 `find_runtime()`，加 `for_launch` 参数区分用途，避免切号重启走错二进制
- 2026-12-06 环境备注：本机 WorkBuddy 内置 Python 3.13 缺 fastapi/uvicorn/apscheduler 且 sqlalchemy 2.0.23 与之不兼容；服务须用系统 Python 3.11 启动（依赖齐全），日志与 start.bat 的 `python` 指向需留意
