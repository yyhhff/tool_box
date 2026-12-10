# TASK-0108 呀呀法语登录修复：旧应用同域云服务重建

- **状态**：进行中（已上线待真机验收：验证码发送链路线上验证 200，B 方案因平台点选机制不可行改走 A 同域代理）
- **优先级**：高
- **项目**：french-learner
- **创建日期**：2026-12-07
- **完成日期**：

## 原始需求

> 线上登录页点「获取验证码」提示发送失败，反复重试无效。诊断确认：页面跑在旧应用 `wbapp_EJ9n73H0NPfXIMXefG2J9F`（域名 `yaya-french`），云服务却开在新应用 `wbapp_Axofthq5Vhewj6RD0IncyL`（域名 `yaya-french-cloud`），平台按客户端 Origin 白名单返回 403，浏览器呈现为 CORS 失败。用户选 B：保住旧链接，在旧应用下重建云服务环境。

## 需求分析

- **目标**：旧链接 `https://yaya-french.app.workbuddy.host/?sharecode=DDDL37CYWW` 不变，邮箱验证码登录可用；云数据、白名单、LLM 在旧应用自己的云服务环境里重新具备。
- **改动点**（引用项目地图 `docs/project_content.md`）：
  - `tools/french-learner/deploy_workbuddy/frontend/js/cloud-config.js`（换旧应用 publicConfig）
  - `tools/french-learner/deploy_workbuddy/`（覆盖发布到旧应用）
  - 旧应用云服务环境（云数据库 24 表 / 72 策略 / 5 RPC / 白名单 / 语料种子）
  - `tasks/active/TASK-0106-french-cloud-full-deploy.md`（关联）
- **涉及数据**：云数据库（PostgreSQL）24 表 + 语料种子；白名单两邮箱 `iayuhg@qq.com` / `2273508857@qq.com`。

## 方案（已确认）

> 2026-12-07 用户先选 B（旧应用重开云服务），但平台 activate 的归属确认机制在团队会话下无法识别用户点选，四次调用均返回 ambiguous；按"两次规则"停止重试，改走 A 同域代理，用户已在流程中确认继续。

- **实际执行 A 方案**：前端 `cloud-config.js` endpoint 改为本站 `/api/cloudrelay`（SDK 拼出同域 `/.cloud/*`）；后端新增 `cloud_relay.py` 透明转发到新云应用 `https://yaya-french-cloud.app.workbuddy.host`，保留现有云库 24 表 / 白名单 / RPC 不迁移。
- 转发头白名单：auth 路径只传 content-type / publishableKey / accept（网关注入的 Authorization 属另一 client 会 401）；数据库与 LLM 路径额外带 SDK 自己的 Authorization。响应头剥离 hop-by-hop，SSE 用 read1 流式透传，请求用 asyncio.to_thread 避免阻塞。
- B 方案（旧应用重开云服务 + 重建 24 表）未执行：平台归属确认在团队会话下不可行。
- **风险与限制**：
  - 旧应用云服务是全新环境，旧新应用之间数据不互通；新应用云库保留但不再被线上使用。
  - `activate` 需要用户确认，若拒绝则回到 A 方案重议。

## 子任务

- [x] 领号登记（本文件）+ 刷新上下文
- [~] B 方案开通旧应用云服务：四次尝试均被平台归属确认机制拦下，改走 A（已记录）
- [~] 旧应用云数据库重建：A 方案复用新应用云库，无需重建
- [x] 后端 `cloud_relay.py` 同域转发 + 前端 endpoint 改本站；本地浏览器验证"验证码已发出"
- [x] 覆盖发布旧链接（多次），线上浏览器验证转发 200 + 提示"验证码已发出"，无页面报错
- [ ] 真机收码登录闭环（需用户邮箱）+ 归档 + 地图更新 + Git 提醒

## 验收标准

> `[x]` 真机验收通过 / `[~]` 开发完成或自测通过待真机 / `[ ]` 未完成

- [x] 线上浏览器点「获取验证码」不再提示发送失败：转发 200 + 提示"验证码已发出"（2026-12-07 验证）
- [~] 白名单邮箱实际收到邮件、输入验证码登录成功——调试期间已向 iayuhg@qq.com 与 2273508857@qq.com 各发出真实验证码，收码与验码待用户真机确认
- [~] 登录后 AI 对话返回真实内容、数据写云数据库——链路已接通，真机待用户验
- [ ] 旧链接真机验收通过后：任务归档、地图更新、Git 提醒

## 变更记录

- 2026-12-07 创建；用户先选 B，平台归属确认在团队会话下反复失败，改走 A 同域代理。
- 2026-12-07 三次线上问题的根因链：① 直接跨域 → 403 origin not allowed；② 走代理但注入头带到云 API → 401 invalid_grant；③ auth 路径误带 Authorization → 401。最终按路径区分请求头，线上验证 200。
- 2026-12-07 全量回归：后端 16 用例、前端 api 12/12、cloud 5 checks 全绿；`py_compile` 通过；线上 /api/health ok、链接不变。
- 2026-12-07 遗留：会话里多出一个误建应用 `wbapp_3qgY2rOgrIqdT0wiKLD69n`（换目录发布时平台自动创建，域名带 -00987），未使用，可在云服务管理页删除。
