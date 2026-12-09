# TASK-0118 呀呀法语登录 invalid_grant 根治（残留旧会话续期）

- **状态**：已完成（已归档）
- **优先级**：高
- **项目**：tools/french-learner
- **创建日期**：2026-12-09
- **完成日期**：2026-12-09

## 原始需求

用户提供真机 Network 响应：验码接口返回 `verification_token`（payload：iayuhg@qq.com / project=wb-261207142617-1949-d9a9db9e650 / type=verification / exp=1796787197），随后收到 `{"error":"invalid_grant","error_description":"the session is invalid, expired or issued for another client"}`。用户确认方案后要求「按方案修并发布」。

## 需求分析

- **目标**：消除旧会话自动续期导致的 `invalid_grant`，避免验码成功后仍被残留会话干扰；用新验证码可一次登录并保持刷新后登录态。
- **改动点**（引用项目地图 `docs/project_content.md`）：`tools/french-learner/deploy_workbuddy/js/cloud-login.js`、`js/cloud.js`、`frontend/js/` 双镜像及对应 `tests/`、`frontend/tests/`。
- **涉及数据**（引用数据地图 `docs/data_content.md`）：浏览器 localStorage `workbuddy-cloud.session.<publishableKey>`（SDK 持有，不入库）、`yaya_cloud_email`（本项目持有，验码后写入）。

## 方案（已确认）

> 用户 2026-12-09 通过选择器确认「按方案修并发布（推荐）」。

- **实现思路**：
  1. `verifyOtp` 成功后 SDK 已提交完整 session；登录页直接用该 session 调 `rememberCloudEmail`，不再二次 `getSession()`（避免触发旧会话续期）。
  2. `boot()` 检测到无有效登录态（含 SDK 返回 error 导致 getSession 抛错）时，主动 `signOut()` 清掉 SDK 残留 session 与本地 email 缓存，再渲染登录表单。
  3. 双镜像同步 + 行为级单测覆盖「旧会话 invalid_grant 不阻断新登录」「验码 session 直接绑定」「刷新不循环」。
- **改动点清单**：
  - `tools/french-learner/deploy_workbuddy/js/cloud-login.js` 与 `frontend/js/cloud-login.js`
  - `tools/french-learner/deploy_workbuddy/js/cloud.js` 与 `frontend/js/cloud.js`（如需暴露 session 规范化工具）
  - `tools/french-learner/deploy_workbuddy/tests/` 与 `frontend/tests/` 对应测试
  - 新增验证文档 `tools/french-learner/docs/TASK-0118_INVALID_GRANT_VERIFY.md`
- **风险与限制**：真机收码登录闭环必须由用户本人完成；SDK 内部 token 刷新行为由 CDN 版本决定，本任务不改 SDK。
- **用户确认日期**：2026-12-09

## 子任务

- [x] 工程：双镜像代码修复 + 行为级单测（165/165 两目录全绿）
- [x] 质量：独立验证用例与回归清单文档（TASK-0118_INVALID_GRANT_VERIFY.md v1.1）
- [x] 主理人：独立核验双镜像 diff、两目录全量测试、线上发布与回归（11:36）
- [x] 真机：用户用新验证码完成登录 + 刷新保持（用户 2026-12-09 14:10 会话确认「真机通过了」）

## 验收标准

- [x] 双镜像 `js/*` ↔ `frontend/js/*` 与 `tests/*` ↔ `frontend/tests/*` 全 diff 为空
- [x] 两目录 `node --test` 全绿且无回退（基线 159 → 165/165；后续任务基线 170/170）
- [x] 线上核验：首页 200、login.html 200 含 cloud-login.js、health 完整模式、线上 JS 与本地逐字一致、H-03 肯定式四类特征命中 + 否定式「验码段无裸 getSession()」通过，链接不变
- [x] 真机：新验证码一次登录成功，刷新后保持登录态，Network 不再出现 `invalid_grant`（用户 2026-12-09 14:10 会话确认）

## 变更记录

- 2026-12-09 创建；`tasks/next_id.txt` 原值 117 已被 TASK-0117 占用，本次领号 118 并写回 119（计数器滞后 1，已记录避免重号）。
- 2026-12-09 11:36 发布成功（链接不变）。发布返回 applicationSyncWarning：应用发布态未同步到云端（18302 taskConversationId does not belong to caller），链接可用但管理页可能显示未发布，再发布一次通常可同步；属账号归属问题，未换参数重试。
- 2026-12-09 14:10 用户会话确认「真机通过了」，M-01~M-03 完成；验证文档升 v1.2、门控 PASS，本任务归档。
