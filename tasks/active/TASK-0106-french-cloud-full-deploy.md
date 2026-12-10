# TASK-0106 呀呀法语全量部署（WorkBuddy 云服务版）

- **状态**：进行中（已上线待真机验收：2026-12-07 用户切回原账号后覆盖发布成功，旧链接已升级为全量版；开发+自测完成，登录/AI/数据/语音真机待用户验收）
- **优先级**：高
- **项目**：french-learner
- **创建日期**：2026-12-07
- **完成日期**：

## 原始需求

> 呀呀法语目前发布在哪里，没在云服务看到它 → 用户给出线上链接 `https://yaya-french.app.workbuddy.host/?sharecode=DDDL37CYWW` → 「全量部署」→「ai用workbuddy自带的呗，语音服务要么放在同一个应用中，要么放到另一个云服务器中」→「workbuddy也提供云数据库吧，我不接受匿名访客消耗我的积分，可以搞个邀请制，只对白名单用户开放使用」。

## 需求分析

- **目标**：线上链接保持不变，把离线演示版升级为全栈版：邮箱验证码登录 + 邀请邮箱白名单、AI 走 WorkBuddy 免密钥 LLM（仅登录可调用）、19 张表全量迁云数据库持久化、语音（ASR/TTS）留在同一个发布应用内。
- **改动点**（引用项目地图 `docs/project_content.md`）：
  - `tools/french-learner/deploy_workbuddy/`（线上绑定的发布目录，appId `wbapp_EJ9n73H0NPfXIMXefG2J9F`）
  - `tools/french-learner/deploy_workbuddy/backend/`（19 张 SQLite 表、routers、ai.py、tts.py）
  - `tools/french-learner/deploy_workbuddy/frontend/`（login.html、index.html、js/*）
  - `docs/project_content.md` / `docs/data_content.md`（发布与数据说明索引）
- **涉及数据**（引用数据地图 `docs/data_content.md`）：
  - 后端 SQLite `backend/data/yaya.db` 的 19 张表 → WorkBuddy 云数据库（托管 PostgreSQL）
  - 语料 JSON（场景/输入文本/试题/语法卡）→ 云数据库只读表或保留静态随包

## 方案（已确认）

> 2026-12-07 方案已提交，用户通过选择卡片确认：①邀请邮箱白名单；②19 张表全量迁移；③接受云 LLM 残余风险。

- **实现思路**：
  1. 复用线上 appId 开通云服务（UI 弹窗用户确认），拿到 `publicConfig` 写入前端云配置；发布时覆盖原链接。
  2. 前端引入 `@tencent-ai/workbuddy-cloud-sdk` CDN 版，共享一个 `cloud` 实例，承载 Auth/Database/LLM。
  3. 邮箱验证码登录；云数据库建 `invited_emails` 白名单表（客户端不可读写）+ `is_invited(email)` RPC；登录后校验，不在名单拦截。
  4. 云 LLM 设 `accessMode=authenticated`（服务端挡匿名）；前端流式取回结果，随请求交后端沿用中文校验/词卡逻辑。
  5. 19 张表按「用户数据 owner_id + RLS 行隔离 / 语料表 public read」建表、灌数据；前端数据访问改走 `cloud.database`，后端保留无状态计算与语音。
  6. ASR 同进程 tiny 模型；TTS 在同应用加 `edge-tts`，失败回退浏览器语音。
- **改动点清单**：
  - `deploy_workbuddy/frontend/js/cloud.js`（新增：SDK 初始化、登录、白名单、数据访问封装）
  - `deploy_workbuddy/frontend/index.html` / `login.html`（引入 SDK + 登录/闸门 UI）
  - `deploy_workbuddy/frontend/js/views/*`（数据读写改 cloud.database）
  - `deploy_workbuddy/backend/ai.py`（新增接收 LLM 结果入口）
  - `deploy_workbuddy/backend/routers/tts.py` + `backend/requirements-web.txt`（edge-tts 同应用）
  - 云数据库表/RLS/函数（通过内置数据库工具创建）
  - 线上应用覆盖发布
- **风险与限制**：
  - 白名单对懂技术的已登录访客不是硬隔离（云 LLM 无按 uid 的服务端闸门）；用户已明确接受。
  - `inspect` 当前只列出 PDF 翻译服务，呀呀 appId 需复用；若平台拒绝绑定，停手询问，不新建应用换域名。
  - `edge-tts` 依赖沙箱外部网络；失败回退浏览器语音。
  - 全量 19 表迁移改动面大，需逐模块回归。
- **用户确认日期**：2026-12-07

## 子任务

- [x] 领号登记（本文件）并刷新上下文
- [~] 开通云服务：用户选择新建应用 `wbapp_Axofthq5Vhewj6RD0IncyL`（域名 `yaya-french-cloud.app.workbuddy.host`），publicConfig 已写入前端，LLM 已开启且 accessMode=authenticated
- [x] 架构：产出映射文档 `deploy_workbuddy/docs/CLOUD_MIGRATION_MAP.md`（18 核心表 + 白名单 + 5 模块表、74 端点逐项分类、RPC 与静态投影方案）
- [x] 云数据库：24 表 + 72 条 RLS + 5 RPC（含 5 参 log_grammar_error）+ 语料种子（场景 4/课文 106/句行 536/词汇 686）+ 白名单 iayuhg@qq.com 与 2273508857@qq.com
- [x] 前端：云 SDK 初始化、邮箱登录、白名单闸门、AI 调用点改云 LLM
- [x] 前端：24 表数据访问改 cloud.database（shim 接管 39 端点，静态投影敏感键零下发）
- [x] 后端：AI 接收 LLM 结果入口；chat 云模式零 SQLite 写；4 个无状态端点；TTS 同应用 edge-tts（16 用例自测通过）
- [x] 本地自测（venv + PORT=8123 烟测）+ 静态检查 + 前端测试（api 12/12、cloud 5 checks 全绿）
- [~] 覆盖发布到原链接成功（2026-12-07，链接不变）；线上连通性已验（标题/health/CORS/sharecode 网关），登录/AI/数据/语音真机交互待用户验收
- [ ] 真机验收通过后：归档 + 两张地图更新 + Git 提醒

## 验收标准

> `[x]` 真机验收通过 / `[~]` 开发完成或自测通过待真机 / `[ ]` 未完成

- [~] 未登录与非白名单邮箱无法进入应用，且无法触发云 LLM（服务端 401）——前端闸门已实现，云 LLM accessMode=authenticated，真机交互待用户验
- [~] 白名单邮箱登录成功后，真实对话 AI 返回非空中文反馈——链路已接通，真机待用户验
- [~] 云数据库 24 表可读可写、按 auth.uid() 行隔离——建表/RLS 已独立复核，真机跨用户读写待用户验
- [~] 语音按钮出 ASR 识别结果、TTS 同应用合成——实现完成，真机待用户验
- [x] 打开 `https://yaya-french.app.workbuddy.host/?sharecode=DDDL37CYWW` 已升级为全量版：标题正确、/api/health 返回 ok、云 API 跨域放行、链接不变（2026-12-07 curl 验证）
- [ ] 真机验收通过后：任务文件归档、地图更新、Git 提醒

## 变更记录

- 2026-12-07 创建；用户确认三项选择：邀请邮箱白名单 / 19 表全量上云 / 接受云 LLM 残余风险。
- 2026-12-07 偏差：平台拒绝复用未注册的旧 appId `wbapp_EJ9n73H0NPfXIMXefG2J9F`；用户选择新建云服务应用 `wbapp_Axofthq5Vhewj6RD0IncyL`，因此会产生新链接，旧链接保留离线版。实际 SQLite 表为 18 张 + 白名单 1 张 = 云库 19 张，另补 5 张模块表，共 24 张。
- 2026-12-07 阻塞：从 `deploy_workbuddy/` 发布时平台返回 SITES_ACCOUNT_MISMATCH——该目录历史绑定的 `wbapp_EJ9n73H0NPfXIMXefG2J9F` 属于另一账号，当前账号无权发布；未发布任何内容，旧分享链接不受影响。按工具指引停止重试，等用户切换回原账号并明确要求后再发布。
- 2026-12-07 解除并上线：用户切回原账号后要求「再发布」，同参数覆盖发布成功，shareLink 仍为 `https://yaya-french.app.workbuddy.host/?sharecode=DDDL37CYWW`（sandboxId 86708606baa446b39008d82d9ff4d34f）。线上验证：页面标题正确、/api/health ok、云 API（yaya-french-cloud 域）从旧域跨域预检放行（CORS 200）。平台提示发布态未同步到云端管理页（taskConversationId 不属于调用者），链接可用但管理页可能显示未发布，再发布一次可同步。
- 2026-12-07 登录页两轮修复并再次覆盖发布（用户两次要求「再发布」，均在切回原账号后）：① styles.css `.auth-submit` 加 `width:100%` + login.html styles v42→v43，修按钮文字溢出；② auth.js `redirectToLogin` 透传 `sharecode` 到 login.html 查询串（原只塞进 next，分享网关 403 导致页面不加载）+ cloud-login.js `showMessage` 在 `#authMsg` 被 replaceChildren 删除时重建提示框 + sw.js 缓存 v5→v6（SHELL_CORE styles v43）。本地与线上浏览器端到端验证均通过：跳转 URL 带 sharecode、SDK object、按钮 2 个、无效邮箱点击提示「先填一个有效的邮箱吧～」、无页面报错；线上 sw.js CACHE=v6。白名单邮箱收码登录、AI 与语音仍待用户真机。
