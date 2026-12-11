# tool_box 项目长期记忆

> 跨会话必须持续遵守的环境/工具事实。用户明确要求（2026-12-06）：环境使用细节由我记住并在新会话直接遵守，不让用户记。

## Python 环境（TASK-0105，2026-12-06 根治）

- **统一运行环境**：`data/cache/toolbox-venv/`（不入 git）。解释器 = `data/cache/toolbox-venv/Scripts/python.exe`，系统 Python 3.11.9 + `--system-site-packages`（复用系统 site-packages，零下载）。
- **绝不用裸 `python`/`pip`**：WorkBuddy 内置 3.13.14 精简运行时是 IDE bash 终端 PATH 首位（缺 fastapi/uvicorn/apscheduler），且 `python` 与 `pip` 指向不同环境。PowerShell/cmd 不受影响（只有系统 3.11）。我在 IDE 终端跑任何工具/测试/脚本时，一律用上面的 venv 绝对路径。
- **自检**：`tools/check_env.bat`（只读，检查 venv 存在/版本/依赖/pip 同源）。若 venv 失效（系统 Store Python 升级/重装导致 home 路径变），该脚本会打印重建命令：**用系统 3.11 执行 `python -m venv --system-site-packages data\cache\toolbox-venv`**；不自动删目录，先确认再重建。
- **已统一 venv 的启动脚本**：`tools/workbuddy-multi-account/start.bat`、`tools/game-video-kit/start_serve.bat`、`tools/annual_report_reader/start.bat`（3 个，均用 `%~dp0..\..\data\cache\toolbox-venv\Scripts\python.exe`）。`tools/xianyu-bot/start.bat` 与 `start_webui.bat` 用各自绝对 venv（pdf2zh-next-venv），本就绕开 PATH，不动。约定由 `tools/tests/test_launcher_venv.py` 锁定（5 例）。
- **8010 多账号服务**：`workbuddy-multi-account` 的 `start.bat` 内置 cleanup 会按 `data/cache/workbuddy-multi-account/port.json` 杀掉当前监听实例。2026-12-06 时 PID 21760 由用户用 `start.bat` 正常启动（系统 3.11），不要随意实跑该 bat 打断服务；验证环境改动只做静态 + venv 内导入，不实跑该 bat。

## 呀呀法语 WorkBuddy 应用账号归属（TASK-0117，2026-12-09；TASK-0127/0125 已收敛为单账号）

- **2026-12-10 起单账号架构已落地**：站点应用 `wbapp_EJ9n73H0NPfXIMXefG2J9F`（域名 `yaya-french.app.workbuddy.host`）自身承载云服务 + 全部云库（登录闸门 is_invited/invited_emails/dialogue_turns + VN 全部 22 函数与 vn_runs/vn_trace，mode=enforce）+ LLM。当前账号即 owner，不再需要切号操作。
- 老云应用 `wbapp_Axofthq5Vhewj6RD0IncyL`（yaya-french-cloud）已退役待用户手动删除；其上的旧用户数据未迁移（用户拍板不迁）。误建空应用 `wbapp_3qgY2rOgrIqdT0wiKLD69n` 同样待删。
- relay 保留为同域转发层（`cloud_relay.py` 上游=同域站点应用），SDK 头搬运依赖它，不去 relay。发布参数、SW 版本纪律（改 JS 必升 `yaya-cache-vN`）、双副本同步（frontend/ 与外层 js/）等约定不变。

## 呀呀法语 OTP 真机：必须用抗重启脚本（TASK-0126，2026-12-10）

- **后续任何 OTP 真机验收，一律用 `tools/french-learner/tests/e2e/otp_resilient.sh`**，不再手工跨工具调用走 UI：两阶段 `send`（发码+verificationId 落盘 data/cache，600 权限）→ 用户给码 → `verify <码>`（单命令内验码+写 dialogue_turns+select 回读 id，用完删凭证）→ `close`。
- **绝不重犯的四坑**：① 凭证只存 sessionStorage → daemon 空闲重启就丢、用户验证码作废（故落盘）；② 跨调用用 snapshot 的 e5/e6 ref → 浏览器重启即失效（故页内 import cloud.js 调 SDK 底层）；③ Node 裸 fetch 打分享域 403（故页内 eval）；④ 短时间反复发码触发 10min≤3/hour≤5 频控（故只发一次、429 即退不重试）。发码冷却要等最早那次满 1 小时，冷却期别反复要验证码浪费用户信任。

## 呀呀法语 VN 语义判定模型选择（TASK-0133，2026-12-11）

- **verdict=NULL 的第二真因不是平台无模型，而是慢模型超时**：SDK `models.list()` 首项 `auto` 跑完整语义提示实测 25.7s，前端 `SEMANTIC_TIMEOUT_MS=3500` 必超时；`deepseek-v4.1-flash` 实测 1.0s 且返回合法 5 键。语义判定需传模型偏好 `['deepseek-v4.1-flash','hy4flash-free','fast-model']`，聊天/翻译不要跟着换模型（避免全局行为漂移）。
- 排查手法：在**已登录的同一浏览器页内** import `cloud.js`，分别量 `llmText` 原始返回/耗时与各候选模型完整提示耗时；不要只看 step 的 `semantic_verdict=null`（降级为 null 吞掉异常）。

## 呀呀法语发布：双副本 + 完整参数（TASK-0121，2026-12-09）

- **真正被 serve 的前端目录是 `tools/french-learner/deploy_workbuddy/frontend/`，不是 `deploy_workbuddy/js/`。** 完整后端模式下 `backend/app.py:151/200` 把 `FRONTEND_DIR=backend.parent/frontend` 挂到 `/`，外层 `deploy_workbuddy/js/` 只是历史镜像。改任何前端 JS 必须落 `frontend/`，再 cp 同步到外层镜像并 `diff`/`md5sum` 校验两副本一致；只改外层会导致线上完全不生效（2026-12-09 五项修复因此白发布一次）。快速判断被 serve 的是哪份：线上抓 `js/api.js` 与本地两副本比 md5。
- **发布参数必须用已验证的完整组合**：`directory=.../deploy_workbuddy`、`language=python`、`installCmd=pip install -r requirements.txt`、`startCmd=python serve.py`、`port=8000`、`appName=呀呀法语`、`domainPrefix=yaya-french`、`userAskedToPublish=true`（当轮用户明确同意才设）。只传 `language=python` 会让工具自动探测到 `app.py`，加载模块但不启 uvicorn → `SITES_START_FAILED`（端口 3000 不通，sandbox 重启一度断链）。静态 `language=static` 会让 `/api/cloudrelay` 404、验证码必失败，不可用。
- **线上核验**：用 Node `fetch` 带 `?sharecode=DDDL37CYWW`（裸 curl 被分享网关拦）；health 返回 `{code:0,data:{status:ok,version:1.0.0}}` = 完整后端模式；比对线上 js 文本特征串确认修复真上线，别只看 HTTP 200。改 JS 必须升 `sw.js` 的 `yaya-cache-vN` 与所有 `?v=N`，否则 cache-first 挡住更新。

## 协作约定

- 每次任务拆多角色（PM/架构师/后端/测试等）并行分析、总指挥收口、Git 维护、分阶段汇报（用户 2026-11-17 要求，跨项目通用）。
- 项目强制流程见 `AGENTS.md`：读两张地图 → 方案确认后动手 → 领号登记 → 逐条验收 → 归档 → 更新地图 → 提醒 Git。验收三态：开发完成 / 自测通过 / 真机验收通过，未做真机不勾 `[x]`。
