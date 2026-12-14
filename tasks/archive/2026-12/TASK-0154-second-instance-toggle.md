# TASK-0154 Web 面板增加「双开第二实例」开关

- **状态**：待真机验收（开发完成、16/16 新单测 + 72/72 全套绿、HTTP status 接口实测；真机点开关留用户窗口）
- **优先级**：中
- **项目**：tools/workbuddy-multi-account
- **创建日期**：2026-12-14
- **完成日期**：

## 原始需求

> 前端增加开关吧

承接 TASK-0153（双开第二 WorkBuddy 窗口已就绪、真机机制验证通过）：把"启动第二实例"从手动双击 `start_second_instance.bat` 变成 Web 管理面板上的一个开关，一键启停，并在面板显示当前双开状态。

## 需求分析

- **目标**：在面板顶部常驻一个开关，打开=启动隔离的第二 WorkBuddy 窗口，关闭=精确终止第二实例进程；面板实时显示状态。
- **改动点**（引用项目地图 `docs/project_content.md`）：
  - `tools/workbuddy-multi-account/services/second_instance_service.py`（新增，封装 find_binary/start/stop/status + env 清洗，逻辑与 bat 对齐）
  - `tools/workbuddy-multi-account/api/second_instance.py`（新增，3 个 API 路由）
  - `tools/workbuddy-multi-account/server.py`（注册路由）
  - `tools/workbuddy-multi-account/static/index.html`（顶部开关 UI + JS）
  - `tools/workbuddy-multi-account/tests/test_second_instance.py`（新增，mock 进程）
- **涉及数据**（引用数据地图 `docs/data_content.md`）：
  - `data/cache/workbuddy-second-config/`（已登记；第二实例 configDir，本任务不改结构）
  - 状态判定依据：命令行含隔离 `--user-data-dir=...\workbuddy-second-config\app` 的进程

## 方案（已确认）

- **实现思路**：
  - 后端 service 内置启停逻辑，不依赖外部 shell 的 env 干净（后端自身可能从 IDE 终端启动、继承 `ELECTRON_RUN_AS_NODE=1` 等脏变量——正是 TASK-0153 真机踩的两个坑）。
  - `find_binary()` 动态找 `versions/*/WorkBuddy-app.exe`，支持 `WORKBUDDY_APP_EXE` 覆盖；`start()` 删除 13 项脏变量 → 设 `WORKBUDDY_CONFIG_DIR` → `DETACHED_PROCESS|CREATE_NEW_PROCESS_GROUP` + DEVNULL 分离启动；`stop()` 按命令行隔离 userData 特征定位 PID 并终止；`status()` 按同特征查活。
  - 新增 API：`GET /api/second-instance/status`、`POST /api/second-instance/start`、`POST /api/second-instance/stop`。
  - 前端顶部 header 常驻开关（复用 `.switch` CSS）+ 状态文字，点击调 API 后回显；切号类操作加"先关双开"提示。
  - 不动任何云资源。
- **改动点清单**：见上"改动点"；另更新 README、两张地图索引行。
- **风险与限制**：
  - 关闭靠进程命令行特征匹配，匹配不到如实报"未发现第二实例"，绝不误杀主窗口。
  - 开关只能启停进程，登录另一账号仍需用户手动扫码；uid 正确性需目视确认。
  - 双开期间工具内"切号/设为客户端登录"会误杀第二实例，面板加提示。
- **用户确认日期**：2026-12-14（顶部常驻 + 启动/关闭双向）

## 子任务

- [x] 子任务 1：领号登记（TASK-0154，计数器 154→155）
- [x] 子任务 2：后端 `second_instance_service.py` + `api/second_instance.py` + `server.py` 注册
- [x] 子任务 3：前端顶部开关 UI + JS + 切号提示
- [x] 子任务 4：单测（mock，不真启进程）16 例全绿
- [ ] 子任务 5：真机验收（用户窗口：点开关启/停、主窗口与端口不受影响）—— 留用户窗口
- [x] 子任务 6：README + 两张地图 + 收尾归档

## 验收标准

- [x] 验收 1：领号 154 且计数器写回 155、看板登记（`[~]` 自测）
- [x] 验收 2：单测全绿（项目 venv，新 16/16 + 全套 72/72），env 清洗清单静态断言含 13 项关键变量（`[~]` 自测）
- [x] 验收 3：`GET /api/second-instance/status` 实测返回 running=false/pids=[]/config_dir 正确；`start`/`stop` 幂等且不误杀主窗口（16 例 mock 全绿）（`[~]` mock 自测）
- [x] 验收 4：前端顶部开关调对 API、状态回显正确、切号提示在位，`node --check` JS 语法通过（`[~]` 静态 + mock）
- [ ] 验收 5：真机——点开关能启动隔离第二窗口（新进程 userData 隔离）、关闭后进程清退、主窗口与 8010/52933 不受影响（`[ ]` 待用户窗口，真机未做不得勾 `[x]`）
- [x] 验收 6：README v1.9.0 + 两地图索引行 + 任务归档 + 工作日志到位（`[~]` 自测）

## 变更记录

- 2026-12-14 创建；方案确认（顶部常驻开关 + 启动/关闭双向），领号 154。
- 2026-12-14 实施：后端 service+API+注册、前端开关、16 例单测全绿、全套 72/72、HTTP status 实测通过；README v1.9.0 + 两地图同步；真机点开关留用户窗口，验收 5 保持 `[ ]`。
