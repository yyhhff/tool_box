# TASK-0135 · 根治 E2E 登录态丢失：持久化 session + 测试账号分层验证

- **状态**：完成（持久化根治真机验证通过；4.5 闸门按 runbook 保留 [~]，发现的 bug 由 TASK-0136 修复）
- **完成日期**：2026-12-11
- **优先级**：高
- **项目**：tools/french-learner
- **创建日期**：2026-12-11
- **完成日期**：
- **背景**：TASK-0134（4.5 同意双闸真机 UI）连续多次因 agent-browser daemon 空闲重启清 session/localStorage、长 eval 超时（os error 10060）而失败，反复烧验证码。用户拍板：根因重构——测试账号登录态持久化，登录无关功能直连、登录相关才验码。

## 原始需求
彻底解决反复烧验证码的问题。开测试账号（用户指定 `iayuhg@gmail.com`）：与登录无关的功能直接用持久化测试账号验证，与登录有关的功能正常接受验证码。验码登录后把卡住的 4.5 同意双闸真机 UI 补验一起跑掉。

## 根因分析
- 全部 E2E 脚本用 agent-browser **默认 session**，`session info` 显示 `restoreStatus: not_configured`，登录态只在 SDK 内存单例 + 页面 storage。
- daemon 空闲重启 / 长 eval 超时重建 → 上下文全清 → 每次都要重新验码 → 反复烧码 + 频控（10min≤3/hour≤5）。
- 工具原生支持 `agent-browser --session <id> --restore` 自动持久化 cookies/localStorage/sessionStorage 到 `~/.agent-browser/sessions/`。最小实验已验证：写入 localStorage 标记 → close 自动保存 → 重新 open 后 `restoreStatus: loaded`、标记完整恢复。

## 已确认方案
1. 固定 session `yaya-e2e` + `--restore`，登录态自动落盘，daemon 重启自动恢复——登录一次，后续剧情验证零验证码。
2. `otp_resilient.sh` 全命令走 `yaya-e2e` session；`verify` 成功后 `close` 触发自动保存。
3. 新增会话体检 `check`：探测登录态，有效直接跑、无效才提示发码（区分两类验证）。
4. 4.5 UI 脚本改用 `yaya-e2e` session + 单次 eval 模式（对齐已成功的 vn_enforce_full_e2e.sh），避免长流程超时。
5. 安全：state 文件含明文 token → 设 `AGENT_BROWSER_ENCRYPTION_KEY` 加密、排除 git、用完 `state clear`/`session` 清理；不写进任何文档明文。

## 改动点定位
- `tools/french-learner/tests/e2e/otp_resilient.sh`（session/restore + 体检 + 保存）
- `tools/french-learner/tests/e2e/vn_gates_consent_ui.sh`、`vn_consent_resume.sh`（yaya-e2e session）
- `.gitignore`（排除 `~/.agent-browser/sessions/` 之外的本地 state；state 默认在主目录，不入仓库，确认即可）
- `tools/french-learner/tests/e2e/README_SESSION.md`（复用约定，工具内部文档）

## 子任务
- [x] 领号登记（TASK-0135，next_id 135→136）
- [x] 1. 验证 `--restore` 持久化机制（最小实验已过：restoreStatus=loaded、localStorage 跨重启恢复）
- [x] 2. 改造 otp_resilient.sh：session 层(AB) + check 体检 + close 触发自动保存；语法通过、check 输出 NOT_LOGGED_IN 正确
- [x] 3. 改造 4.5 UI 脚本（主脚本+resume）走 yaya-e2e session + README_SESSION.md
- [x] 3.5 把 iayuhg@gmail.com 加入邀请名单（云端 invited_emails + 本地快照，is_invited=true 已验证）
- [x] 4. 发码登录（gmail 未收到→用户改 QQ）：iayuhg@qq.com 验码 OK、email 绑定写入（email_bound=true，修了 verify 漏写绑定的坑）、turn 回读 id=18
- [x] 5. 杀/重建 daemon + 页面 reload 后 check=OK（requireInvitedUser ok），登录态跨重启仍在，零验证码 —— 根治目标达成
- [~] 6. 4.5 UI 补验：真实 UI 链路打通；中发现产品 bug（step_no 字符串/数字），已由 TASK-0136 修复并真机验证剧情推进到 step 6；但好感度未自然升 L3(9分)、daemon 超时干扰，consent 闸门 41006 未触发，按 runbook 保留 [~]（闸门逻辑已由 TASK-0131 受控 state 验证过）
- [x] 7. 随 TASK-0136 一并归档 TASK-0134/0135、更新 task_state、文档、提醒 Git

## 验收标准
- [x] `[x]` otp_resilient.sh / 4.5 脚本语法通过、session 参数一致、state 落主目录不入库
- [x] `[x]` 一次验码登录后，重建 daemon + reload，登录态仍有效（check=OK|iayuhg@qq.com，无需再验码）
- [~] `[~]` 4.5 UI 补验：真实 UI 链路打通，但好感度未升 L3 + daemon 超时，41006 未自然触发；闸门逻辑已由 TASK-0131 受控 state 验证，按 runbook 保留 [~]
- [x] `[x]` 后续剧情验证复用持久登录态（TASK-0136 的 step 6 推进全程零验证码）

## 风险与限制
- `iayuhg@gmail.com` 未在既有受邀记录中；离线无法核实（anon 查 is_invited 被拒、invited_emails 表 anon 读空）。验码后若被邀请闸门挡住，立即通知用户改用已受邀 qq 邮箱，不反复试。
- state 文件含明文 token；必须加密 + 不入库 + 用完清理。
- 4.5 闸门需好感度升到 L3（9分，阈值 L1:2/L2:5/L3:9/L4:14）；自然推进 14 幕未必到得了，到不了按 runbook 保留 `[~]`，不造假。

## 变更记录
- 2026-12-11 创建并领号；根因重构方案经用户确认（测试账号 gmail，登录后 4.5 一起跑）。
- 2026-12-11 实施完成：otp_resilient.sh 走 yaya-e2e 持久 session + check 体检 + verify 补写 email 绑定；gmail 加入邀请名单（云端+本地，is_invited=true）；gmail 未收到码→用户改 QQ 邮箱。验码 `133682` 成功（email_bound=true、id=18），close 落盘后重建 daemon + reload 均保持登录（check=OK），根治目标真机验证通过。
- 2026-12-11 4.5 补验中发现**新产品 bug**（非工具、非登录态）：`vn.js` 推进成功后用 `typeof result.step_no === 'number'` 判定同步 step_no，但云端 RPC 返回字符串 "1" → 页面 step_no 恒为 0 → 第2幕起 41001「步号跳步」，剧情实际只能推进一幕。页内手动 `Number()` 同步后第2幕 code=0，根因确证。修复需改 vn.js 一行（兼容数字字符串），属新决策点。
- 附带发现（次要）：main.js 启动 `/api/health` 抖动会 `setOffline()` 且无自动恢复，导致正常登录态下聊天仍走离线演示、submitUserText 拿不到 turn id；测试时页内置 `state.online=true` 绕过。可另领号修。
