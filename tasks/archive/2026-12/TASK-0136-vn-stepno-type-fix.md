# TASK-0136 · VN 剧情 step_no 字符串/数字类型不匹配导致只能推进一幕

- **状态**：完成
- **优先级**：高
- **项目**：tools/french-learner
- **创建日期**：2026-12-11
- **完成日期**：2026-12-11
- **背景**：TASK-0135 的 4.5 consent 闸门真机 UI 补验中发现——剧情推进到第2幕起全报 41001「步号跳步」。根因确证：云端 `vn_step_atomic` RPC 返回 `step_no` 为字符串 `"1"`，而 `vn.js` 用 `typeof result.step_no === 'number'` 判定才同步页面 step_no，导致页面 step_no 恒为 0，服务端按跳步拒绝。这是用户可感知的真 bug（剧情实际只能推进一幕）。

## 需求与结果
1. ✅ 修 vn.js step_no 同步：新增 `normalizeStepNo(raw)` 纯函数（数字/非负整数串→数字，非法→null 保持原值），第 295 行改用该函数。
2. ⚠️ main.js 启动 `/api/health` 抖动 `setOffline()` 无自动恢复：**未修**，记入风险另领号（测试时页内 `state.online=true` 绕过）。
3. ✅ 缓存 v18 + import v14 + 双副本 md5 一致 + 单测 + 重发布 + 线上核验。
4. ⚠️ 4.5 consent 闸门：剧情连续推进到 step 6（bug 修复真机验收达成），但好感度未自然升到 L3(9分)，闸门 41006 未触发，按 runbook 保留 `[~]`。

## 子任务
- [x] 领号登记（TASK-0136，next_id 136→137）
- [x] 1. 修复 vn.js step_no 同步（normalizeStepNo）+ 6 例单测（含端到端 p_step_no 1→2 防 41001 复现）
- [x] 2. 缓存 v18 + import v14（api/cloud-login/main）+ index.html main.js v13 + E2E 默认 v14 + 双副本 md5 校验
- [x] 3. 重发布（完整后端参数）+ 线上核验（vn.js normalizeFn 命中、旧同步消失、sw v18/api v14/html main v13）
- [~] 4. 4.5 consent 闸门真机：剧情连续推进 step 6（修复验证通过），好感度 anais=4 未到 L3，41006 未自然触发，保留 [~]
- [x] 5. 归档 + task_state + 地图/记忆 + 提醒 Git

## 验收标准
- [x] `[x]` 单测：206 例 / 204 通过 / 2 失败（两失败为 TASK-0125 陈旧断言基线遗留，非本任务引入）；新增 6 例全绿
- [x] `[x]` 真机：修后版本剧情连续推进到 step 6（旧版卡 step 0/1），step_no 正确同步数字、lastCode=0 —— bug 修复验收达成
- [~] `[~]` 真机 4.5：consent 闸门 41006 未自然触发（好感度未到 L3 + daemon 超时干扰），闸门逻辑已由 TASK-0131 受控 state 验证过，保留 [~]

## 变更记录
- 2026-12-11 创建领号；根因由 TASK-0135 真机补验确证，用户确认「先修 bug 再补验 4.5」。
- 2026-12-11 engineering-lead 完成 vn.js 修复 + 6 例单测（vn_step_no.test.mjs），204/206（2 基线遗留失败）。
- 2026-12-11 主理人收口：升版本（sw v18 / import v14 / main.js v13）、双副本 md5 一致、重发布 verified=true、线上特征串全命中；真机剧情推进 step 6 验证 bug 修复；4.5 闸门保留 [~] 按用户拍板归档。
