# tool_box 项目长期记忆

> 跨会话必须持续遵守的环境/工具事实。用户明确要求（2026-12-06）：环境使用细节由我记住并在新会话直接遵守，不让用户记。

## Python 环境（TASK-0105，2026-12-06 根治）

- **统一运行环境**：`data/cache/toolbox-venv/`（不入 git）。解释器 = `data/cache/toolbox-venv/Scripts/python.exe`，系统 Python 3.11.9 + `--system-site-packages`（复用系统 site-packages，零下载）。
- **绝不用裸 `python`/`pip`**：WorkBuddy 内置 3.13.14 精简运行时是 IDE bash 终端 PATH 首位（缺 fastapi/uvicorn/apscheduler），且 `python` 与 `pip` 指向不同环境。PowerShell/cmd 不受影响（只有系统 3.11）。我在 IDE 终端跑任何工具/测试/脚本时，一律用上面的 venv 绝对路径。
- **自检**：`tools/check_env.bat`（只读，检查 venv 存在/版本/依赖/pip 同源）。若 venv 失效（系统 Store Python 升级/重装导致 home 路径变），该脚本会打印重建命令：**用系统 3.11 执行 `python -m venv --system-site-packages data\cache\toolbox-venv`**；不自动删目录，先确认再重建。
- **已统一 venv 的启动脚本**：`tools/workbuddy-multi-account/start.bat`、`tools/game-video-kit/start_serve.bat`、`tools/annual_report_reader/start.bat`（3 个，均用 `%~dp0..\..\data\cache\toolbox-venv\Scripts\python.exe`）。`tools/xianyu-bot/start.bat` 与 `start_webui.bat` 用各自绝对 venv（pdf2zh-next-venv），本就绕开 PATH，不动。约定由 `tools/tests/test_launcher_venv.py` 锁定（5 例）。
- **8010 多账号服务**：`workbuddy-multi-account` 的 `start.bat` 内置 cleanup 会按 `data/cache/workbuddy-multi-account/port.json` 杀掉当前监听实例。2026-12-06 时 PID 21760 由用户用 `start.bat` 正常启动（系统 3.11），不要随意实跑该 bat 打断服务；验证环境改动只做静态 + venv 内导入，不实跑该 bat。

## 客户端凭据路径：5.13.1 已迁到 configDir/auth（TASK-0158，2026-12-14 根治）

- **铁律**：WorkBuddy 桌面端登录凭据现在在 `~/.workbuddy/auth/workbuddy-desktop.info`（= `<WORKBUDDY_CONFIG_DIR|~/.workbuddy>/auth/`）；旧 `%LOCALAPPDATA%\CodeBuddyExtension\Data\Public\auth\workbuddy-desktop.info` 是 5.13.1 升级复制后**弃用的残留副本**，客户端不再读它。升级留 `.info.migrated` 标记（appVersion 5.13.1，migratedAt 2026-12-13T15:20:04Z）。
- 工具 `find_auth_file()` 已改：override → `default_auth_file()`（固定 home 基准，不读会被双开改写的 configDir env）→ configDir 新布局 → 旧路径兼容；**见到 migrated 标记绝不回退旧路径**。`activate_account` 回退构造复用 `default_auth_file()`。第二实例隔离 auth 由 `credential_inject_service` 单独处理。
- 历史症状：读写弃用旧副本 → 面板提示"切换成功"但实际没切号 + 任务迁移误报 SAME_ACCOUNT。排查先对照新旧路径 uid/mtime/size 与快照，再看客户端进程 userData/configDir，别怀疑业务代码或云端限制。真机切号会强杀重启客户端、中断会话，需用户自行触发。

## 签到：凭据快照会被吊销 + 成功判定看业务结果（TASK-0159，2026-12-15 根治）

- **凭据快照 401 ≠ JWT 过期**：客户端每次刷新 token，旧 token 会被服务端作废；`workbuddy-multi-account/credentials/*.info` 的 JWT exp 没到也会 401。此时签到必然不涨积分，必须 `POST /api/accounts/{id}/refresh` 用客户端当前凭据覆盖快照；且 `refresh_snapshot` 已加 uid 校验，客户端当前账号与目标账号不符会返回 `UID_MISMATCH` 拒绝（避免把 3773 刷进 849f）。要修 my-work（849f）须先切号登录该账号。
- **成功判定铁律**：`ok=True`/HTTP 200 只代表流程跑完，业务真相在 `daily_checkin.success`；API 失败返回 422 + 真实原因、前端/定时日志按真实结果提示与统计。`is_already_checked_in` 必须带 HTTP code，401/网络错误空 body 不算"今日已签"，否则写 0 分假成功记录。排查此类"点了 N 次都说成功"先只读探上游状态接口对照三份凭据，再看 API/前端/定时三处判定是否一致。
- 2026-12-15 真机基线：my-second 刷新后签到 +100，云端 `total_credits` 2400→2500、streak 25；8010 服务新代码 PID 20624（用户 bat 窗口已被替换）。

## 双开会话同步：绝不置空 user_id（TASK-0157，2026-12-14 根治）

- **铁律**：`services/session_sync_service.py` 同步两实例 local 会话时**绝不改写 user_id/transport**。v1.10.0（TASK-0156）曾每 30s 无条件 `UPDATE sessions SET user_id=''`，把用户在窗口里新建会话的归属抹掉 → 用户报"会话丢失/侧栏空"。根因是备份时间序列实证（同步前 73共享+3×3773+11×849f → 同步后全共享；新建 3773 会话 30s 后被清空），不是物理删除、正文没动。
- **现状**：改为保留每行原始归属的并集补齐；被污染 15 条已从备份恢复，两库稳定 73共享+4×3773+11×849f；79/79 单测；服务已新代码重启。回滚备份在 `data/cache/workbuddy-multi-account/rollback-backups/20261214-225055/`。
- **取舍**：侧栏只认 `user_id=? OR user_id=''`，全量双账号共享与保留归属不可兼得；现在各账号只看自己的 + 原本共享的。要再动这块先看 README v1.11.0 + 本条，别重犯置空。

## 切号任务迁移「第二个账号侧边栏可见」= 云端限制，本地无解（TASK-0037/0056/0107，2026-12-14 复核）

- **现象**：切到第二个账号后侧边栏全空（用户 2026-12-14 截图）。
- **根因（TASK-0056 反编译已确认，勿重复排查）**：侧边栏权威列表来自云端 `GET /v2/as/conversations/`，本地 `sidebar-list-snapshot.json` 只是 seed、会被 ListChange 覆盖（stale=true）；客户端 `updateConversation` 不支持改会话归属，只认 title/visibility/status/extraInfo/expertId/locale。→ 本地写快照 + sessions.user_id **无法**让任务在另一个账号侧边栏持久可见。
- **本地现状（12-14 只读）**：两 uid 快照各 73 条且 id 集合一致、跨账号 dry-run unchanged=73/73、verify 抽样 5/5 保留；47/47 单测过；服务 PID 12748（12-14 16:58 重启，TASK-0107 代码已生效）；sessions 849f=93 / 3773=8（后者仅 sites-deploy）。卡点纯在云端，本地代码/数据无缺陷。
- **三个历史任务**（TASK-0037/0056/0107）真机切号验收项仍未做，不勾 `[x]`。要「真可见」只剩两条路：① 用户授权真机切号观察（会强杀 6 个 WorkBuddy-app.exe、中断当前会话）；② 接受这是客户端按账号隔离会话的设计限制，不在本地修。用户 2026-12-14 选择「仅只读/静态收尾、不真机」，故本轮只固化结论不改数据。

## 呀呀法语 WorkBuddy 账号与云资源归属（TASK-0117，2026-12-09；2026-12-11 补充两账号事实）

- **用户有两个 WorkBuddy 账号都在开发本项目，但只有当前账号的资源用于部署发布**（用户 2026-12-11 明确）。线上服务绑定当前账号应用 `wbapp_EJ9n73H0NPfXIMXefG2J9F`（域名 `yaya-french.app.workbuddy.host`），它承载云服务 + 全部云库（登录闸门 is_invited/invited_emails/dialogue_turns + VN 22 函数与 vn_runs/vn_trace，mode=enforce）+ LLM；当前账号即 owner。
- **关键含义**：另一个账号下建的云表/函数/数据/邀请名单**不会出现在生产环境**，上云前必须先确认目标应用 ID 属于部署账号；不要假设"在任一账号建好"就等于线上可用。工具（`db_list_tables` 等）会校验应用归属，非当前账号应用直接返回 `does not belong to caller`，可据此快速判断账号归属。
- **双账号盘点结论（2026-12-11，只读）**：发布账号 `wbapp_EJ9n73H0NPfXIMXefG2J9F` 侧完全健康——13 表（7原有+6新增）、32 函数、语料 8/48/60、邀请名单 3 邮箱（本地快照一致）、VN 数据 60对话/20存档/19trace，无遗漏。老应用 `wbapp_Axofthq5Vhewj6RD0IncyL` 确属另一账号、当前工具无权读取；`invited_emails.note` 含 "from legacy cloud app" 证明历史数据曾从老账号迁到新账号且成功。**因此 TASK-0140 的 6 表 4 函数缺失是单纯漏建，不是建错账号**——复盘根因 2 已据此订正。另两个应用（误建空应用 `wbapp_3qg...`、PDF翻译 `wbapp_Hh5...`）无云服务、无害。
- 老云应用 `wbapp_Axofthq5Vhewj6RD0IncyL`（yaya-french-cloud）已退役待用户手动删除；其上的旧用户数据未迁移（用户拍板不迁）。误建空应用 `wbapp_3qgY2rOgrIqdT0wiKLD69n` 同样待删。
- relay 保留为同域转发层（`cloud_relay.py` 上游=同域站点应用），SDK 头搬运依赖它，不去 relay。发布参数、SW 版本纪律（改 JS 必升 `yaya-cache-vN`）、双副本同步（frontend/ 与外层 js/）等约定不变。

## 呀呀法语 OTP 真机：必须用抗重启脚本（TASK-0126，2026-12-10）

- **后续任何 OTP 真机验收，一律用 `tools/french-learner/tests/e2e/otp_resilient.sh`**，不再手工跨工具调用走 UI：两阶段 `send`（发码+verificationId 落盘 data/cache，600 权限）→ 用户给码 → `verify <码>`（单命令内验码+写 dialogue_turns+select 回读 id，用完删凭证）→ `close`。
- **绝不重犯的四坑**：① 凭证只存 sessionStorage → daemon 空闲重启就丢、用户验证码作废（故落盘）；② 跨调用用 snapshot 的 e5/e6 ref → 浏览器重启即失效（故页内 import cloud.js 调 SDK 底层）；③ Node 裸 fetch 打分享域 403（故页内 eval）；④ 短时间反复发码触发 10min≤3/hour≤5 频控（故只发一次、429 即退不重试）。发码冷却要等最早那次满 1 小时，冷却期别反复要验证码浪费用户信任。

## 呀呀法语 E2E 登录态持久化（TASK-0135/0136，2026-12-11）

- **后续任何呀呀法语真机 E2E，一律用固定 session `yaya-e2e` + `--restore`**：`agent-browser --session yaya-e2e --restore <cmd>`。登录态（cookies/localStorage/sessionStorage）自动落 `~/.agent-browser/sessions/`，daemon 空闲重启/页面 reload 后自动恢复——**登录一次，后续剧情验证零验证码**。彻底根治旧默认 session 一重启就丢登录、反复烧码的坑。
- `otp_resilient.sh` 三命令：`send`（发码落盘）/`verify <码>`（验码+写 dialogue_turns 回读 id）/`check`（会话体检，OK 就直接跑、NOT_LOGGED_IN 才发码）/`close`。**verify 成功后必须调 `rememberCloudEmail(session,email)` 写 localStorage 的 uid+email 绑定**，否则 `requireInvitedUser()` 判 no-email 跳回 login.html（2026-12-11 两次烧码同因）。close 触发自动保存。
- 测试账号受邀邮箱现 3 个：`iayuhg@qq.com`（历史稳定收码）、`2273508857@qq.com`、`iayuhg@gmail.com`（已加邀名但 Gmail 收不到该站验证码，别用）。云端 `invited_emails` 是权限真相源，加邮箱需 `mcp__genie-baas__workbuddy_cloudservice_db_exec_sql` migrate 写 + 本地 `deploy_workbuddy/data/invited_emails.txt` 快照同步。
- **daemon 对长 eval / 连续多次 eval 不稳定**（os error 10060 超时）：超时后 daemon 重建但持久 session 不丢登录态，可直接探查进度续跑；剧情推进脚本拆短 eval，`vnSubmitUtterance`→`vnStep` 每步独立且记录前清 pending 残留。
- **step_no 坑（TASK-0136 已修）**：云端 `vn_step_atomic` 返回 `step_no` 是字符串 `"1"`，前端必须用 `normalizeStepNo` 转数字再同步 `v.step_no`，否则页面 step_no 恒 0、第2幕起 41001「剧情只能推进一幕」。现有 E2E 默认 `CLOUD_JS_VER=v=14`、SW `yaya-cache-v18`、index main.js `?v=13`。
- 未修风险：① `main.js` 启动 `/api/health` 抖动即 `setOffline()` 且无自动恢复→登录态正常也走离线演示（测试时页内 `state.online=true` 绕过）；② doctor_headache 幕要求说 "j'ai mal"，但全局 forbidden 含 "j ai mal"，设计句会触发 41005（测试改 "Mal a la tete depuis hier."）；③ 4.5 consent 闸门需单角色好感度升 L3(9分)，自然剧情 + daemon 超时下未触发，保留 `[~]`，闸门逻辑已由 TASK-0131 受控 state 验证。

## 呀呀法语 VN 语义判定模型选择（TASK-0133，2026-12-11）

- **verdict=NULL 的第二真因不是平台无模型，而是慢模型超时**：SDK `models.list()` 首项 `auto` 跑完整语义提示实测 25.7s，前端 `SEMANTIC_TIMEOUT_MS=3500` 必超时；`deepseek-v4.1-flash` 实测 1.0s 且返回合法 5 键。语义判定需传模型偏好 `['deepseek-v4.1-flash','hy4flash-free','fast-model']`，聊天/翻译不要跟着换模型（避免全局行为漂移）。
- 排查手法：在**已登录的同一浏览器页内** import `cloud.js`，分别量 `llmText` 原始返回/耗时与各候选模型完整提示耗时；不要只看 step 的 `semantic_verdict=null`（降级为 null 吞掉异常）。

## 呀呀法语发布：双副本 + 完整参数（TASK-0121，2026-12-09）

- **真正被 serve 的前端目录是 `tools/french-learner/deploy_workbuddy/frontend/`，不是 `deploy_workbuddy/js/`。** 完整后端模式下 `backend/app.py:151/200` 把 `FRONTEND_DIR=backend.parent/frontend` 挂到 `/`，外层 `deploy_workbuddy/js/` 只是历史镜像。改任何前端 JS 必须落 `frontend/`，再 cp 同步到外层镜像并 `diff`/`md5sum` 校验两副本一致；只改外层会导致线上完全不生效（2026-12-09 五项修复因此白发布一次）。快速判断被 serve 的是哪份：线上抓 `js/api.js` 与本地两副本比 md5。
- **发布参数必须用已验证的完整组合**：`directory=.../deploy_workbuddy`、`language=python`、`installCmd=pip install -r requirements.txt`、`startCmd=python serve.py`、`port=8000`、`appName=呀呀法语`、`domainPrefix=yaya-french`、`userAskedToPublish=true`（当轮用户明确同意才设）。只传 `language=python` 会让工具自动探测到 `app.py`，加载模块但不启 uvicorn → `SITES_START_FAILED`（端口 3000 不通，sandbox 重启一度断链）。静态 `language=static` 会让 `/api/cloudrelay` 404、验证码必失败，不可用。
- **线上核验**：用 Node `fetch` 带 `?sharecode=DDDL37CYWW`（裸 curl 被分享网关拦）；health 返回 `{code:0,data:{status:ok,version:1.0.0}}` = 完整后端模式；比对线上 js 文本特征串确认修复真上线，别只看 HTTP 200。改 JS 必须升 `sw.js` 的 `yaya-cache-vN` 与所有 `?v=N`，否则 cache-first 挡住更新。

## 云 SQL 灌数据正解（TASK-0140，2026-12-11，根治 base64 损坏坑）

- **`db_exec_sql` 的 `parameters` 可直接传结构化 JSON 数组**：`parameters:[[{...},{...}]]`，`$1::jsonb` 完整解析，`\n`/法文重音/中文全无损。彻底放弃超长 base64 手工复制（曾报 illegal base64 / not UTF-8）。三条模板：texts 用 `jsonb_array_elements($1::jsonb)`；lines/words 用 `CROSS JOIN LATERAL jsonb_array_elements(d->'lines'|'words')` + `ON CONFLICT DO NOTHING` 幂等。
- `input_lines/input_words` 的 `id` 是 identity 自增，INSERT 不提供。函数烟测：`set_config('request.jwt.claim.sub', <合法UUID>, false)` 模拟登录（SECURITY DEFINER 函数要求 auth.uid() 非空），单条 WITH CTE 串起多函数；真机复用 `tests/e2e/rpc_smoke_e2e.sh`（yaya-e2e 会话）。烟测数据用完按 owner_id 精确清除。
- **返回行数即污染信号**（TASK-0143）：大 payload 手工转录后必须逐批比对 `texts/lines/words` 返回数与预期，不能只看「执行成功」——曾因转录失误多插 6 词、错写 2 音标；`ON CONFLICT DO NOTHING` 下重跑清不掉，只能 `DELETE ... USING (VALUES ...)` + `UPDATE ... CASE` 精确修。全量迁移后必做字段级 md5 对比（本地源无 `word_count` 时按权威正则规则重算再比）；`regexp_matches(...,'g')` 是 set-returning，不能放 WHERE，用 `regexp_count`。

## 流程优化约定（2026-12-11 复盘，详见 docs/session-retro-2026-12-11.md）

- **开工前必读仓库内 `docs/workflow-checklist.md`**（TASK-0144 机制化，O1–O6 清单，新坑立刻追加；`AGENTS.md` 已加指针）。**开工前 60 秒自检**：改前端 JS/HTML 必升 `sw.js` 的 `yaya-cache-vN`→实际 `yaya-cache` 名与所有 `?v=N` + 双副本 md5；任何真机 E2E 先 `otp_resilient.sh check`，登录态在就不烧码；发码只发一次、429 即退。
- **工具纪律**：看文件用 Read、搜内容用 Grep、找文件用 Glob，Bash 只做真正的命令操作（git/测试/服务），别用 cat/grep/find 探查；一个文件一次读全，别读十几遍；改文件先 Read 最新内容再 Edit（Write 未先读失败率 9%）；长行输出用 pretty/多行避免截断。
- **验证左移**：云端函数先用模拟 uid 的 SQL 烟测，别等真机 UI；真机只验单测抓不到的（DOM 位置/可见性/登录态/点击渲染）。发布前过完单测→契约→烟测三层，避免"发布→真机崩→再发布"。
- **方向先锁死**：涉及风格/方案动手前一次结构化提问锁死，拍板后写入任务卡不再反复问；工具权限不确定先做一次最小实验，失败即换路线不连试。

## 协作约定

- 每次任务拆多角色（PM/架构师/后端/测试等）并行分析、总指挥收口、Git 维护、分阶段汇报（用户 2026-11-17 要求，跨项目通用）。
- 项目强制流程见 `AGENTS.md`：读两张地图 → 方案确认后动手 → 领号登记 → 逐条验收 → 归档 → 更新地图 → 提醒 Git。验收三态：开发完成 / 自测通过 / 真机验收通过，未做真机不勾 `[x]`。
