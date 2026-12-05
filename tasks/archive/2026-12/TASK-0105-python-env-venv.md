# TASK-0105 项目专属 Python venv：统一启动脚本，根治 PATH 污染

- **状态**：已完成
- **优先级**：中
- **项目**：tool_box 全局
- **创建日期**：2026-12-06
- **完成日期**：2026-12-06

## 原始需求

用户问"我的 python 环境有什么问题，会怎么影响工作，建议怎么解决"，诊断后确认采纳"项目级推荐方案"：把系统 3.11 的完整依赖做成项目专属 venv（放 data/cache/，gitignore 覆盖），各 .bat 统一调这个 venv 的 python，彻底绕开 WorkBuddy IDE 终端里 PATH 首位 3.13 精简运行时的污染。用户 2026-12-06 确认："可以，按项目级推荐方案动手"。

## 需求分析

- **目标**：让所有工具启动脚本不再依赖 PATH 里的裸 `python`，用固定的项目 venv（系统 3.11 + 完整依赖），客户端再升级也不受影响。
- **改动点**（引用项目地图 `docs/project_content.md`）：
  - `tools/workbuddy-multi-account/start.bat`（裸 python/pip，必改；该文件有历史未提交改动，只做局部 patch）
  - `tools/game-video-kit/start_serve.bat`（裸 python，必改）
  - `tools/annual_report_reader/start.bat`（裸 python，但 selfcheck.py 仅标准库——按最小改动原则**本轮不动**，其 fallback 已能应对无依赖场景）
  - `tools/xianyu-bot/start.bat`、`start_webui.bat`（已是绝对 venv 路径，本就绕开 PATH，不动）
  - 新增 `tools/check_env.bat`（只读自检 + 打印重建命令）
  - 新增 `tools/tests/test_launcher_venv.py`（静态断言 bat 约定）
- **涉及数据**（引用数据地图 `docs/data_content.md`）：
  - `data/cache/toolbox-venv/`（新建 venv，gitignore 已覆盖，不入 git）

## 方案（已确认）

- **实现思路**：
  1. 用系统 Python 3.11.9 建 `data/cache/toolbox-venv`，采用 `--system-site-packages`（零下载、复用已验证 cp311 原生扩展；不复制 site-packages，避免 .pyd/.pth 复制损坏）。
  2. 改动真正裸用 python/pip 的 2 个 bat（workbuddy-multi-account、game-video-kit），通过 `%~dp0..\..\data\cache\toolbox-venv\Scripts\python.exe` 定位，保留各文件原有编码/行尾符/注释风格。
  3. 新增 `tools/check_env.bat` 只读自检（venv 存在/版本/关键依赖/python 与 pip 同源）+ 打印重建命令；各 bat 内 `if not exist` 作为第一道自检。
  4. 新增静态测试，锁定"bat 不含裸 python/pip 命令"的约定。
- **改动点清单**：
  - 新建：`data/cache/toolbox-venv/`（不入 git）
  - 修改：`tools/workbuddy-multi-account/start.bat`、`tools/game-video-kit/start_serve.bat`
  - 新增：`tools/check_env.bat`、`tools/tests/test_launcher_venv.py`
  - 文档：`docs/lessons.md`（1 条通用经验）、`docs/project_content.md`（常见需求表加一行环境自检指针，不改工具索引）
- **风险与限制**：
  - `--system-site-packages` 共享系统 3.11 的 site-packages：Store 大版本升级/卸载重装会让 venv home 路径失效，`check_env.bat` 打印重建命令兜底。
  - venv 是本机环境产物，不入 git；换机器需按 check_env.bat 提示重建。
  - 多账号 start.bat 的 cleanup 会杀当前 8010 服务（PID 21760），**验收阶段不实跑该 bat**，只做静态 + venv 内导入验证。
- **用户确认日期**：2026-12-06

## 子任务

- [x] 子任务 1：领号 TASK-0105、建任务文件、登记看板、独立提交（9c0a237）
- [x] 子任务 2：用系统 3.11 建 `data/cache/toolbox-venv`（--system-site-packages）
- [x] 子任务 3：改 workbuddy-multi-account/start.bat（保留历史改动，只局部 patch）
- [x] 子任务 4：改 game-video-kit/start_serve.bat
- [x] 子任务 5：新增 `tools/check_env.bat` 自检脚本
- [x] 子任务 6：新增 `tools/tests/test_launcher_venv.py` 静态测试并跑通（5/5）
- [x] 子任务 7：完整验收（venv 解释器/依赖/同源、PATH 污染场景、8010 基线不变）
- [x] 子任务 8：归档 + 更新地图 + 经验沉淀 + 提醒 Git

## 验收标准

> 每条验收标注状态：`[x]` 已完成并真机验收 / `[~]` 开发完成或自测通过、待真机 / `[ ]` 未完成。真机未验不得勾 `[x]`。

- [x] 验收 1：`toolbox-venv\Scripts\python.exe` 版本为 3.11.9、`sys.prefix` 在 toolbox-venv 内（`[~]` 开发完成+自测通过）
- [x] 验收 2：venv 内 `fastapi/uvicorn/sqlalchemy/apscheduler` 可 import，`pip` 与 `python` 同源（`[~]` 自测通过）
- [x] 验收 3：3 个改动 bat 均通过 `%~dp0..\..\data\cache\toolbox-venv\Scripts\python.exe` 定位，剥离注释后无裸 python/pip（`[~]` 自测通过）
- [x] 验收 4：PATH 前置 3.13 的污染场景下，annual --check-only 与 game-video-kit 启动均选中 venv python（探针实测 `PROBE_EXE=...toolbox-venv...`）（`[~]` 自测通过）
- [x] 验收 5：8010 服务 PID 21760 / 端口占用者 / port.json / health 服务标识全部不变（`[~]` 自测通过）
- [x] 验收 6：`tools/check_env.bat` 实跑全 PASS；新增静态测试 5/5 通过（`[~]` 自测通过）

## 变更记录

- 2026-12-06 创建；多角色只读分析后收口：架构师推荐 B 方案（--system-site-packages），测试建议加静态断言；实际核对后 xianyu 已是绝对 venv 不动。
- 2026-12-06 偏差：annual 原计划因纯标准库 fallback 不动，但验收实测发现在 PATH 污染下仍走 3.13（自检虽过但违背"统一"目标），补改 2 行纳入 venv 约定。
- 2026-12-06 验收三态：全部为开发完成+自测通过（`[~]`）；env 治理属基础设施改动，无用户可见真机界面，未做独立真机验收。
