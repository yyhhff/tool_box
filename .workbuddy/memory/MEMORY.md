# tool_box 项目长期记忆

> 跨会话必须持续遵守的环境/工具事实。用户明确要求（2026-12-06）：环境使用细节由我记住并在新会话直接遵守，不让用户记。

## Python 环境（TASK-0105）

- **统一运行环境**：`data/cache/toolbox-venv/`（不入 git），解释器 `data/cache/toolbox-venv/Scripts/python.exe`（系统 3.11.9 + `--system-site-packages`）。**绝不用裸 `python`/`pip`**：IDE bash 的 PATH 首位是 WorkBuddy 内置 3.13.14 精简运行时（缺 fastapi/uvicorn/apscheduler），且 python 与 pip 指向不同环境；PowerShell/cmd 不受影响。IDE 终端跑任何工具/测试/脚本一律用 venv 绝对路径。
- `tools/check_env.bat` 只读自检；venv 失效（Store Python 升级）时按它打印的命令用系统 3.11 执行 `python -m venv --system-site-packages data\cache\toolbox-venv`，不自动删目录。`tools/tests/test_launcher_venv.py` 锁定 3 个统一 venv 的启动脚本（workbuddy-multi-account / game-video-kit / annual_report_reader）；xianyu-bot 用自带绝对 venv，不动。
- **8010 多账号服务**：`tools/workbuddy-multi-account/start.bat` 内置 cleanup 会按 `data/cache/workbuddy-multi-account/port.json` 杀掉当前监听实例，不要随意实跑该 bat 打断服务；验证环境改动只做静态 + venv 内导入。

## 客户端凭据路径：5.13.1 已迁到 configDir/auth（TASK-0158）

- **铁律**：凭据在 `~/.workbuddy/auth/workbuddy-desktop.info`（`<WORKBUDDY_CONFIG_DIR|~/.workbuddy>/auth/`）；旧 `%LOCALAPPDATA%\CodeBuddyExtension\Data\Public\auth\` 是升级复制后**弃用的残留副本**，客户端不再读。升级留 `.info.migrated` 标记（appVersion 5.13.1）。
- `find_auth_file()`：override → `default_auth_file()`（固定 home 基准，不读会被双开改写的 configDir env）→ configDir 新布局 → 旧路径兼容；**见到 migrated 标记绝不回退旧路径**。`activate_account` 回退构造复用 `default_auth_file()`；第二实例隔离 auth 由 `credential_inject_service` 处理。
- 历史症状：读写弃用旧副本 → 面板提示"切换成功"但实际没切号 + 任务迁移误报 SAME_ACCOUNT。排查先对照新旧路径 uid/mtime/size 与快照，再看客户端进程 userData/configDir，别怀疑业务代码或云端限制。

## 切号执行进程的归属（2026-12-15 实证，重要）

- `activate_account` 会 `taskkill /IM WorkBuddy-app.exe /F` 强杀客户端；**由当前 WorkBuddy 会话派生的进程会在这一步被一并清理**（IDE 后台任务、我用 Bash 后台起的 8010 服务、一次性切号脚本都被清掉），于是 kill 之后的"写回凭据 + 重启客户端"根本没执行，客户端自行重启后凭据仍是原账号 → 切号假失败。21:06 首次尝试日志停在 activate 前即此因；`CREATE_BREAKAWAY_FROM_JOB` 的 detached 脚本同样被清理，`schtasks.exe` 被安全策略黑名单禁止（不可重试/绕过）。
- **正解**：让 8010 服务由用户**双击 `start.bat`** 启动（父进程 explorer，不属会话进程树），再由面板或 HTTP 触发 activate，服务才能跑完全流程。真机切号必然强杀重启客户端、中断当前会话，需用户授权；一次性脚本要能落盘结果以便会话恢复后查。

## 签到：凭据快照会被吊销 + 成功判定看业务结果（TASK-0159）

- **凭据快照 401 ≠ JWT 过期**：客户端每次刷新 token 旧 token 被服务端作废，`credentials/*.info` 的 exp 没到也会 401。此时签到必然不涨积分，须 `POST /api/accounts/{id}/refresh` 用客户端当前凭据覆盖快照；`refresh_snapshot` 有 uid 校验，账号不符返回 `UID_MISMATCH`（避免把 3773 刷进 849f）。要修 my-work（849f）须先切号登录该账号。
- **成功判定铁律**：`ok=True`/HTTP 200 只代表流程跑完，业务真相在 `daily_checkin.success`；API 失败返 422 + 真实原因，前端/定时日志按真实结果提示与统计。`is_already_checked_in` 必须带 HTTP code，401/网络错误空 body 不算"今日已签"，否则写 0 分假成功记录。排查"点 N 次都说成功"先只读探上游状态接口对照三份凭据，再看 API/前端/定时三处判定是否一致。

## 双开会话同步：绝不置空 user_id（TASK-0157）

- **铁律**：`session_sync_service.py` 同步两实例 local 会话时**绝不改写 user_id/transport**。v1.10.0 曾每 30s `UPDATE sessions SET user_id=''` 抹掉新建会话归属 → 用户报"会话丢失/侧栏空"；根因由备份时间序列实证，不是物理删除、正文没动。改为保留原始归属的并集补齐，污染数据已从 `data/cache/workbuddy-multi-account/rollback-backups/20261214-225055/` 恢复。
- **取舍**：侧栏只认 `user_id=? OR user_id=''`，全量双账号共享与保留归属不可兼得；现在各看各的 + 原本共享的。再动这块先看 README v1.11.0 + 本条，别重犯置空。

## 切号任务迁移「第二账号侧边栏可见」= 云端限制，本地无解（TASK-0037/0056/0107）

- **根因（TASK-0056 反编译确认，勿重复排查）**：侧边栏权威列表来自云端 `GET /v2/as/conversations/`，本地 `sidebar-list-snapshot.json` 只是 seed、会被 ListChange 覆盖；客户端 `updateConversation` 不支持改归属。→ 本地写快照 + sessions.user_id **无法**让任务在另一账号侧栏持久可见。12-14 只读复核：两 uid 快照各 73 条且 id 集合一致、dry-run unchanged 73/73、verify 5/5 保留，卡点纯在云端。
- 三个历史任务的真机切号验收项仍未做，不勾 `[x]`。要么用户授权真机切号观察，要么接受这是客户端按账号隔离会话的设计限制；12-14 用户选择「仅只读/静态收尾、不真机」。

## 呀呀法语：账号归属与云资源（TASK-0117）

- **用户有两个 WorkBuddy 账号都在开发本项目，但只有当前账号的资源用于部署发布**。线上绑定应用 `wbapp_EJ9n73H0NPfXIMXefG2J9F`（`yaya-french.app.workbuddy.host`），承载云服务 + 全部云库 + LLM，当前账号即 owner。另一账号下建的云表/函数/数据/邀请名单**不会出现在生产环境**；上云前先确认目标应用 ID 属于部署账号（`db_list_tables` 等对非本账号应用返回 `does not belong to caller`，可据此判断）。
- 老应用 `wbapp_Axofthq5Vhewj6RD0IncyL`（另一账号，旧数据用户拍板不迁）与误建空应用 `wbapp_3qgY2rOgrIqdT0wiKLD69n` 均已退役待用户手动删除；PDF 翻译应用 `wbapp_Hh5...` 无云服务、无害。relay 保留为同域转发层（`cloud_relay.py` 上游=同域站点应用），SDK 头搬运依赖它，不去 relay。

## 呀呀法语：OTP 与 E2E 登录态（TASK-0126/0135/0136）

- **任何 OTP 真机验收一律用 `tools/french-learner/tests/e2e/otp_resilient.sh`**：`send`（发码 + verificationId 落盘 data/cache，600 权限）→ 用户给码 → `verify <码>`（单命令内验码 + 写 dialogue_turns + 回读 id，用完删凭证）→ `close`；`check` 做会话体检。
- **绝不重犯的四坑**：① 凭证只存 sessionStorage → daemon 空闲重启即丢；② 跨调用用 snapshot 的 e5/e6 ref → 浏览器重启失效（改页内 import cloud.js 调 SDK）；③ Node 裸 fetch 打分享域 403（改页内 eval）；④ 反复发码触发 10min≤3/hour≤5 频控（只发一次、429 即退，冷却等最早那次满 1 小时）。
- **任何真机 E2E 一律用固定 session `yaya-e2e` + `--restore`**：登录态落 `~/.agent-browser/sessions/`，daemon 重启后自动恢复，登录一次后续剧情零验证码。**verify 成功后必须调 `rememberCloudEmail(session,email)`** 写 localStorage uid+email 绑定，否则 `requireInvitedUser()` 跳回 login.html。受邀邮箱：`iayuhg@qq.com`（稳定）、`2273508857@qq.com`、`iayuhg@gmail.com`（收不到码，别用）；云端 `invited_emails` 是权限真相源，加邮箱需云 SQL migrate + 本地 `deploy_workbuddy/data/invited_emails.txt` 同步。
- daemon 对长 eval / 连续 eval 不稳定（os error 10060）：脚本拆短 eval，`vnSubmitUtterance`→`vnStep` 每步独立；超时后持久 session 不丢，可续跑。**step_no 坑**：云端 `vn_step_atomic` 返回字符串 `"1"`，前端须 `normalizeStepNo` 转数字，否则第 2 幕起 41001。E2E 默认 `CLOUD_JS_VER=v=14`、SW `yaya-cache-v18`、main.js `?v=13`。
- 未修风险：① `main.js` 启动 `/api/health` 抖动即 `setOffline()` 无自动恢复（测试时页内 `state.online=true` 绕过）；② doctor_headache 设计句触发 forbidden 41005（测试改 "Mal a la tete depuis hier."）；③ 4.5 consent 闸门需好感度 L3(9分)，自然剧情未触发，保留 `[~]`。

## 呀呀法语：VN 语义判定与发布（TASK-0133/0121）

- **verdict=NULL 的第二真因是慢模型超时**：`models.list()` 首项 `auto` 实测 25.7s，前端 `SEMANTIC_TIMEOUT_MS=3500` 必超时；`deepseek-v4.1-flash` 1.0s 且合法 5 键。语义判定传模型偏好 `['deepseek-v4.1-flash','hy4flash-free','fast-model']`，聊天/翻译不跟着换。排查在已登录的同页 import `cloud.js` 量各候选耗时，别只看 `semantic_verdict=null`。
- **真正被 serve 的前端是 `deploy_workbuddy/frontend/`**，外层 `js/` 只是历史镜像；改前端 JS 必落 frontend/ 再 cp 同步 + md5 校验，并升 `sw.js` 的 `yaya-cache-vN` 与所有 `?v=N`（cache-first 会挡更新）。
- **发布参数必须用完整组合**：`directory=.../deploy_workbuddy`、`language=python`、`installCmd=pip install -r requirements.txt`、`startCmd=python serve.py`、`port=8000`、`appName=呀呀法语`、`domainPrefix=yaya-french`、`userAskedToPublish=true`。只传 `language=python` 会加载 app.py 但不启 uvicorn → `SITES_START_FAILED`；`language=static` 会让 `/api/cloudrelay` 404。线上核验用 Node `fetch` 带 `?sharecode=DDDL37CYWW`（裸 curl 被拦），health 应返回 `{code:0,data:{status:ok,version:1.0.0}}`，并比对线上 js 文本特征串，别只看 200。

## 云 SQL 灌数据正解（TASK-0140/0143）

- **`db_exec_sql` 的 `parameters` 可直接传结构化 JSON 数组**：`parameters:[[{...},{...}]]` + `$1::jsonb`，换行/重音/中文无损；放弃超长 base64 手工复制。模板：texts 用 `jsonb_array_elements($1::jsonb)`；lines/words 用 `CROSS JOIN LATERAL jsonb_array_elements(d->'lines'|'words')` + `ON CONFLICT DO NOTHING` 幂等。`input_lines/input_words.id` 是 identity 自增，INSERT 不提供。函数烟测用 `set_config('request.jwt.claim.sub', <合法UUID>, false)` 模拟登录，真机复用 `tests/e2e/rpc_smoke_e2e.sh`，烟测数据按 owner_id 精确清除。
- **返回行数即污染信号**：大 payload 转录后必须逐批比对 `texts/lines/words` 返回数与预期，不能只看"执行成功"（曾多插 6 词、错写 2 音标；`ON CONFLICT DO NOTHING` 下重跑清不掉，只能 `DELETE ... USING (VALUES ...)` + `UPDATE ... CASE` 精确修）。全量迁移后做字段级 md5 对比；`regexp_matches(...,'g')` 是 set-returning 不能放 WHERE，用 `regexp_count`。

## 流程与协作约定

- **开工前必读 `docs/workflow-checklist.md`**（O1–O6）。60 秒自检：改前端 JS/HTML 必升 SW 版本 + `?v=N` + 双副本 md5；真机 E2E 先 `otp_resilient.sh check`。
- **工具纪律**：看文件用 Read、搜内容用 Grep、找文件用 Glob，Bash 只做真正的命令操作；改文件先 Read 最新内容再 Edit；长行输出用 pretty/多行。
- **验证左移**：云端函数先 SQL 烟测，真机只验单测抓不到的（DOM/可见性/登录态/点击渲染）；发布前过完单测→契约→烟测三层。**方向先锁死**：风格/方案动手前一次结构化提问，拍板后写入任务卡不再反复问；权限不确定先做一次最小实验，失败即换路线不连试。
- 每次任务拆多角色并行分析、总指挥收口、Git 维护、分阶段汇报（用户 2026-11-17 要求）。强制流程见 `AGENTS.md`：读两张地图 → 方案确认后动手 → 领号登记 → 逐条验收 → 归档 → 更新地图 → 提醒 Git；验收三态（开发完成/自测通过/真机验收通过），未做真机不勾 `[x]`。
