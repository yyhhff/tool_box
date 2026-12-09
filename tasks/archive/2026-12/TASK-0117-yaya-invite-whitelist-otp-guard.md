# TASK-0117 呀呀法语：修复"名单邮箱被拒"误判 + OTP 登录防爆破加固

- **状态**：已完成（已归档）
- **优先级**：高
- **项目**：tools/french-learner（deploy_workbuddy 发布包 + 双份 js/frontend 镜像）
- **创建日期**：2026-12-09
- **完成日期**：2026-12-09

## 原始需求

> 我用的邀请名单邮箱为什么说这个邮箱不在邀请名单里，暂时不能进入呀呀。
> 怎么避免对邮箱或者获取验证码功能的爆破。
> 你验证好后才能交付给我，避免多次返工。

用户选择器决策：① 白名单＝切回有权限账号由主理人直接查证；② 防爆破＝服务端完整加固。

## 需求分析

- **目标**：
  1. 定位并修复"白名单邮箱 iayuhg@qq.com 仍被拒"的真因，让用户能进主界面；
  2. 在服务端代理层实现 OTP 发码/验码防爆破，前端仅做体验层；
  3. 全部改动经端到端验证后才交付。
- **改动点**（引用项目地图 `docs/project_content.md`）：
  - `tools/french-learner/deploy_workbuddy/js/cloud.js`（+ `frontend/js/` 镜像）
  - `tools/french-learner/deploy_workbuddy/js/cloud-login.js`（+ `frontend/js/` 镜像）
  - `tools/french-learner/deploy_workbuddy/backend/cloud_relay.py`
  - 新增 `tools/french-learner/deploy_workbuddy/backend/relay_guard.py`（如采用）
- **涉及数据**（引用数据地图 `docs/data_content.md`）：
  - 云端 `invited_emails` 表（`wbapp_Axofthq5Vhewj6RD0IncyL`，只读核验）
  - 不改数据文件

## 根因（已实测，2026-12-09）

云端侧完全正常：
- `iayuhg@qq.com` 在 `invited_emails` 表内，`length=13` 无空格；
- `SELECT is_invited('iayuhg@qq.com')` 返回 `true`；
- 函数 `SECURITY DEFINER` + `lower(email)=lower(p_email)`，`proacl` 含 `authenticated`，定义正确。

前端侧取错字段（真因）：
- SDK `getSession()` 返回的 `session.user` 由 `Dt()` 构造，只含 `id/name/avatarUrl/raw`，**不含 email**；
- 邮箱只由 `getUser()`（走 `/v1/user/me`，`Fe()` 映射）提供；
- 但 `cloud-login.js:104` 用 `session.user.email`、`cloud.js:sessionEmail()` 也取 `session.user.email` → 恒为 `undefined` → `isInvited(undefined)` 直接返回 false → 提示"不在邀请名单"。
- `main.js:61` 的 `requireInvitedUser()` 同样中招。

## 方案（已确认）

- **实现思路**：
  1. 邮箱来源改为 `auth.getUser()`（必要时 `getSession()` 兜底），三处统一：`sessionEmail` / `requireInvitedUser` / 登录页验码后闸门；双份镜像同步。
  2. 服务端 `relay_guard`：发码冷却（邮箱+IP）、验码失败锁定、邀请名单前置且静默同构响应、去 `isExistingUser` 泄露、body 上限、结构化审计（hmac 脱敏）；仅拦 auth 路径，不碰 VN RPC / SSE。
  3. 前端仅体验层：发码倒计时、验码失败计数、统一错误文案。
- **改动点清单**：
  - `js/cloud.js` + `frontend/js/cloud.js`：email 取值 + 去 isExistingUser 泄露
  - `js/cloud-login.js` + `frontend/js/cloud-login.js`：闸门 email 来源 + 倒计时/文案
  - `backend/relay_guard.py`（新增）+ `backend/cloud_relay.py`（接入）
  - 测试：`frontend/tests/cloud.test.mjs`、`backend/tests/test_relay_guard.py`（如框架允许）
- **风险与限制**：
  - 云侧 OTP 码长/有效期/尝试上限/429 阈值不可配，relay 前置只能降流量；
  - `X-Forwarded-For` 可伪造（沙箱 `forwarded_allow_ips=*`），限流主键以规范化邮箱为准、IP 仅辅助；
  - 邀请名单服务端前置需名单 source：当前无 service key，采用本地受控快照（待 owner 提供权威名单，或复用云 RPC 的 authenticated 通道）；不得引入静默降级到 localStorage 假成功。
  - 多实例进程内计数不共享，当前单实例可接受。
- **用户确认日期**：2026-12-09
- **终态裁定（2026-12-09）**：email 取值未沿用上文 `getUser()` 方案，改为 `pending.email` + `yaya_cloud_email` 缓存；原因见 `TASK-0118` 与验证文档 v1.2。下文子任务/验收按终态填写。

## 子任务

- [x] T1 engineering-lead：修 email 取值真因（双镜像），去 isExistingUser 泄露。**终态裁定**：方案改为 `pending.email` + `yaya_cloud_email` 缓存（不再依赖 `getUser()`/`user/me`，后者经 relay 会 401）
- [x] T2 engineering-lead：服务端 relay_guard（发码冷却/验码锁定/邀请前置/body 上限/审计），auth 路径隔离，不碰 VN RPC/SSE
- [x] T3 quality-lead：产出端到端验证用例（发码/冷却/枚举/验码锁定/邀请前置同构/RPC 回归/SSE 回归/前端），并给出逐条预期状态码
- [x] T4 主理人：云端实测核验（is_invited 返回、白名单行）+ 前端测试 + 发布 + 线上 curl 回归
- [x] T5 主理人：真机浏览器收码登录验收——用户 2026-12-09 14:10 会话确认「真机通过了」

## 验收标准

- [x] 云端 `is_invited('iayuhg@qq.com')` = true 且白名单无空格（已实测 2026-12-09）
- [x] email 取值终态为 `pending.email` + `yaya_cloud_email` 缓存（不再依赖 `getUser()`/`user/me`），双份镜像一致（diff 为空）；当前基线 170/170×2
- [x] 发码同邮箱冷却返回 429 且不打上游；不同邮箱枚举响应同构、无 isExistingUser
- [x] 验码连错锁定返回 429；正确码放行
- [x] VN `vn_step_atomic` RPC 与 SSE 回归不受 guard 影响
- [x] 发布后线上 health 200、发码链路 200/429 符合预期、首页 200
- [x] 真机：用户用 iayuhg@qq.com 收码登录进主界面，连续刷新保持（用户 2026-12-09 14:10 会话确认）

## 变更记录

- 2026-12-09 创建；根因由"白名单缺失"推翻，确认为 SDK session.user 无 email 字段的前端误判。
- 2026-12-09 已发布（账号切回后）线上回归通过；真机反馈"验证码不对"后又反馈"刷新死循环 2 个地址"。
- 2026-12-09 死循环根因（主理人实测截图+代码定位）：验码 `verifyOtp` 成功后 session 已建立，但 `isInvited(email)` 若抛错会被 catch 统一报成"验证码不对"，而 `rememberCloudEmail(session,email)` 在 isInvited 之后未执行 → 本地邮箱缓存缺失。此后 `cloud-login.js:33` 的 boot() 只要 getSession 有 session 就 location.replace(next) 跳首页，首页 `requireInvitedUser()` 因 no-email 又 redirectToLogin 踢回 login.html → 双向死循环（截图 1566 请求）。
- 2026-12-09 用户选择器确认：**根治修复**（① boot() 跳首页前校验本地邮箱缓存有效，否则清残缺 session；② rememberCloudEmail 提前到 isInvited 之前；③ catch 区分错误类型，不再把名单查询失败误报成"验证码不对"）。分派 engineering-lead 实施，quality-lead 验证。
- 2026-12-09 返工实施完成并发布：三处根治均已落地线上并核验生效；双镜像一致、两目录各 155/155；新增 cloud-login-loop.test.mjs（9 例）+ entry.contract 断言更新；safeNext 自指防护未改（CONCERNS 可接受，已留痕）。线上首页 200/health 完整模式/发码链路正常。剩真机死循环消除 + 登录闭环待用户验收（M-00/M-01/M-02）。
- 2026-12-09 14:10 用户会话确认「真机通过了」。最终 email 方案裁定为 `pending.email` + `yaya_cloud_email` 缓存，验证文档 v1.2 按终态改写并判 **CONCERNS（非阻断）**：未受邀邮箱真实收信 M-02 未单独执行，服务端同构响应已验。本任务归档。
