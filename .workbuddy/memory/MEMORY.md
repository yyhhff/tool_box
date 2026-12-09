# tool_box 项目长期记忆

> 跨会话必须持续遵守的环境/工具事实。用户明确要求（2026-12-06）：环境使用细节由我记住并在新会话直接遵守，不让用户记。

## Python 环境（TASK-0105，2026-12-06 根治）

- **统一运行环境**：`data/cache/toolbox-venv/`（不入 git）。解释器 = `data/cache/toolbox-venv/Scripts/python.exe`，系统 Python 3.11.9 + `--system-site-packages`（复用系统 site-packages，零下载）。
- **绝不用裸 `python`/`pip`**：WorkBuddy 内置 3.13.14 精简运行时是 IDE bash 终端 PATH 首位（缺 fastapi/uvicorn/apscheduler），且 `python` 与 `pip` 指向不同环境。PowerShell/cmd 不受影响（只有系统 3.11）。我在 IDE 终端跑任何工具/测试/脚本时，一律用上面的 venv 绝对路径。
- **自检**：`tools/check_env.bat`（只读，检查 venv 存在/版本/依赖/pip 同源）。若 venv 失效（系统 Store Python 升级/重装导致 home 路径变），该脚本会打印重建命令：**用系统 3.11 执行 `python -m venv --system-site-packages data\cache\toolbox-venv`**；不自动删目录，先确认再重建。
- **已统一 venv 的启动脚本**：`tools/workbuddy-multi-account/start.bat`、`tools/game-video-kit/start_serve.bat`、`tools/annual_report_reader/start.bat`（3 个，均用 `%~dp0..\..\data\cache\toolbox-venv\Scripts\python.exe`）。`tools/xianyu-bot/start.bat` 与 `start_webui.bat` 用各自绝对 venv（pdf2zh-next-venv），本就绕开 PATH，不动。约定由 `tools/tests/test_launcher_venv.py` 锁定（5 例）。
- **8010 多账号服务**：`workbuddy-multi-account` 的 `start.bat` 内置 cleanup 会按 `data/cache/workbuddy-multi-account/port.json` 杀掉当前监听实例。2026-12-06 时 PID 21760 由用户用 `start.bat` 正常启动（系统 3.11），不要随意实跑该 bat 打断服务；验证环境改动只做静态 + venv 内导入，不实跑该 bat。

## 呀呀法语 WorkBuddy 应用账号归属（TASK-0117，2026-12-09）

- **同一浏览器登录账号下，不同 WorkBuddy 应用分属不同 owner，工具按应用归属校验权限，不是"登录了就能操作所有应用"。** 呀呀法语涉及两个应用，必须分别切到各自的归属账号才能操作：
  - 云服务版 `wbapp_Axofthq5Vhewj6RD0IncyL`（publishableKey `wbpk_Axofthq5Vhewj6RD0IncyL…`，域名 `yaya-french-cloud.app.workbuddy.host`）：查/改 `invited_emails` 白名单、`is_invited` RPC、end_users 用此应用 ID。账号不对报 `18302 does not belong to caller`。
  - 站点发布版 `wbapp_EJ9n73H0NPfXIMXefG2J9F`（发布产物 `.wbapp_EJ9n73H0NPfXIMXefG2J9F.genie`，域名 `yaya-french.app.workbuddy.host`）：部署/重发用此应用。账号不对报 `SITES_ACCOUNT_MISMATCH`；此时**本次不发布任何内容、线上不受影响**，按工具规则停止重试，等用户切回原账号后同参数重发（链接不变）。
- **两者账号归属需分别确认**：能查白名单 ≠ 能发布。遇到权限错先认准是"云服务"还是"站点发布"链路，提示用户切对应账号，不要换参数/换应用绕过，也不要反复重试。

## 呀呀法语发布：双副本 + 完整参数（TASK-0121，2026-12-09）

- **真正被 serve 的前端目录是 `tools/french-learner/deploy_workbuddy/frontend/`，不是 `deploy_workbuddy/js/`。** 完整后端模式下 `backend/app.py:151/200` 把 `FRONTEND_DIR=backend.parent/frontend` 挂到 `/`，外层 `deploy_workbuddy/js/` 只是历史镜像。改任何前端 JS 必须落 `frontend/`，再 cp 同步到外层镜像并 `diff`/`md5sum` 校验两副本一致；只改外层会导致线上完全不生效（2026-12-09 五项修复因此白发布一次）。快速判断被 serve 的是哪份：线上抓 `js/api.js` 与本地两副本比 md5。
- **发布参数必须用已验证的完整组合**：`directory=.../deploy_workbuddy`、`language=python`、`installCmd=pip install -r requirements.txt`、`startCmd=python serve.py`、`port=8000`、`appName=呀呀法语`、`domainPrefix=yaya-french`、`userAskedToPublish=true`（当轮用户明确同意才设）。只传 `language=python` 会让工具自动探测到 `app.py`，加载模块但不启 uvicorn → `SITES_START_FAILED`（端口 3000 不通，sandbox 重启一度断链）。静态 `language=static` 会让 `/api/cloudrelay` 404、验证码必失败，不可用。
- **线上核验**：用 Node `fetch` 带 `?sharecode=DDDL37CYWW`（裸 curl 被分享网关拦）；health 返回 `{code:0,data:{status:ok,version:1.0.0}}` = 完整后端模式；比对线上 js 文本特征串确认修复真上线，别只看 HTTP 200。改 JS 必须升 `sw.js` 的 `yaya-cache-vN` 与所有 `?v=N`，否则 cache-first 挡住更新。

## 协作约定

- 每次任务拆多角色（PM/架构师/后端/测试等）并行分析、总指挥收口、Git 维护、分阶段汇报（用户 2026-11-17 要求，跨项目通用）。
- 项目强制流程见 `AGENTS.md`：读两张地图 → 方案确认后动手 → 领号登记 → 逐条验收 → 归档 → 更新地图 → 提醒 Git。验收三态：开发完成 / 自测通过 / 真机验收通过，未做真机不勾 `[x]`。
