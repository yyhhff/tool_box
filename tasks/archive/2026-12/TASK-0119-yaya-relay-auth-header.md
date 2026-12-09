# TASK-0119 呀呀法语转发层鉴权头串号根治

- **状态**：已完成（已归档）
- **优先级**：高
- **项目**：tools/french-learner
- **创建日期**：2026-12-09
- **完成日期**：2026-12-09

## 原始需求

用户真机验证码登录后，`verify` 200、`signin` 200，但 `is_invited` 返回 401，页面提示“暂时无法确认邀请资格，请稍后再试～”。用户补充 DevTools 复制的 `is_invited` 请求与响应：`{"error":"invalid_grant","error_description":"the session is invalid, expired or issued for another client"}`。用户确认方案后要求修复并发布到原链接。

## 需求分析

- **目标**：根治分享网关注入的 `Authorization` 被转发层误当作 SDK 会话，导致数据库 RPC/LLM 等登录态接口 401。
- **改动点**（引用项目地图 `docs/project_content.md`）：
  - `deploy_workbuddy/js/cloud.js` / `deploy_workbuddy/frontend/js/cloud.js`：SDK fetch 包装层。
  - `deploy_workbuddy/backend/cloud_relay.py`：转发头白名单与自定义会话头映射。
  - 两目录测试镜像与验证文档。
- **涉及数据**（引用数据地图 `docs/data_content.md`）：
  - 不修改云端数据；仅改变请求鉴权头传递方式，邀请名单真相源仍是云端 `invited_emails` + `is_invited`。

## 方案（已确认）

> 开发前已在会话中向用户提交方案，用户于 2026-12-09 选择“按方案修并发布（推荐）”。

- **实现思路**：
  - 前端：只对发往 `/api/cloudrelay` 且非 `/auth/` 的 SDK 请求，把 `Authorization: Bearer <SDK token>` 移到自定义头 `x-yaya-cloud-token`，删除原 `Authorization`。
  - 后端：转发层绝不把入站 `Authorization` 透传给云端；非 auth 路径只从 `x-yaya-cloud-token` 读取 SDK token，并重建 `Authorization: Bearer <SDK token>`。auth 路径继续不带任何 Authorization。
  - 分享网关注入的会话头因此被隔离，云端只看到 SDK 自己签发的会话。
- **改动点清单**：
  - 双镜像 `js/cloud.js`、`frontend/js/cloud.js`。
  - `backend/cloud_relay.py`（建议抽取纯函数便于单测）。
  - 双镜像测试；新增 Python 转发头单测。
  - 新建 `docs/TASK-0119_RELAY_AUTH_VERIFY.md`；任务看板与记忆。
- **风险与限制**：
  - 旧版 JS 若仍在浏览器缓存中，首次可能缺少自定义头；发布后需强刷或重新打开链接。
  - 自定义头必须被分享网关原样透传；线上黑盒与真机均须验证。
  - 不得破坏 TASK-0117 的 OTP 防爆破、TASK-0118 的验码 session 复用与 boot 清理逻辑。
- **用户确认日期**：2026-12-09

## 子任务

- [x] 工程：双镜像前端 fetch 包装 + 后端转发头映射 + 回归测试
- [x] 质量：独立验证文档与线上/真机验收用例
- [x] 主理人：独立核验双镜像 diff、两目录测试、Python 测试、发布与线上黑盒回归
- [x] 真机：用户用新验证码完成登录，刷新保持，Network 不再出现 `invalid_grant`（用户 2026-12-09 14:10 会话确认「真机通过了」）

## 验收标准

> 每条验收标注状态：`[x]` 已完成并真机验收 / `[~]` 开发完成或自测通过、待真机 / `[ ]` 未完成。真机未验不得勾 `[x]`。

- [x] 前端双镜像 diff 为空；主理人复跑两目录 `node --test` 各 **170/170**（基线 165/165）
- [x] Python 转发头单测覆盖：入站注入 Authorization 被忽略、自定义头映射为云端 Bearer、auth 路径不带 Authorization；主理人复跑 **23/23**（基线 16）
- [x] 线上黑盒：首页/login/health 全 200；无 SDK 票据为 42501（不再 invalid_grant）；有效自定义票据 200 true；无效自定义票据 401 invalid_grant；假注入头 + 有效自定义票据仍 200 true；线上 `cloud.js` 与本地逐字一致
- [x] 真机：新验证码登录后 `is_invited` 200，进入主界面后刷新两次保持登录态（用户 2026-12-09 14:10 会话确认「真机通过了」）
- [x] 回归：本轮未改 `cloud-login.js`/`auth.js`/`relay_guard.py`；TASK-0117/0118 静态契约与既有线上基线保持，真机 M-01 已覆盖发码/验码链路并通过

## 变更记录

- 2026-12-09 创建；`tasks/next_id.txt` 由 119 写回 120。证据：同一 Bearer token 直连云端 RPC 返回 200 true，经 `/api/cloudrelay` 转发返回 401 invalid_grant；不带 Authorization 经转发同样 401，证明入站会话头被分享网关注入。
- 2026-12-09 修复并发布到原链接。工程新增 `createRelayFetch` 与 `_forward_headers`；主理人独立复跑 Node 170/170×2、Python 23/23、diff 为空；线上 H-01~H-04/H-06/H-07 通过。门控停留「待真机验收」，用户需重新收码完成 M-01~M-03。
- 2026-12-09 真机返回 `DATABASE_42501`，定位为 SW cache-first 仍用 v7 旧 `cloud.js`。双镜像 `sw.js` 升 `yaya-cache-v8`，`SHELL_CORE`/页面 script/模块 import 统一加 `?v=8`，两份契约测试同步兼容版本参数。复跑 Node 170/170×2、Python 23/23、diff 为空；重新发布后线上 H-08 命中 v8 与全部版本化引用，H-02 复验 200 true。
- 2026-12-09 14:10 用户会话确认「真机通过了」：M-01~M-03 完成，`is_invited` 200 true、连续两次刷新无 invalid_grant、进入主界面。验证文档门控转 **PASS**，本任务归档；TASK-0117/0118 仍留在活动表，待用户确认是否一并归档。
