# TASK-0134 4.5 同意双闸真机 UI 补验

- **状态**：完成归档（4.5 consent 闸门 41006 真机 UI 未自然触发，按 runbook 保留 [~]；闸门逻辑已由 TASK-0131 受控 state 验证。衍生 TASK-0135 根治登录态、TASK-0136 修复 step_no bug）
- **优先级**：高
- **项目**：tools/french-learner
- **创建日期**：2026-12-11
- **完成日期**：2026-12-11

## 原始需求

> 用户：「先把 4.5 同意双闸补上真机 UI」，并确认用 A 邮箱 `iayuhg@qq.com` 发码。

TASK-0131 中 4.5 仅受控 state 直调 RPC（非真机 UI）标 `[~]`。本任务按 `docs/VN_S9_MANUAL_RUNBOOK.md` §4.5 / `VN_S9_SECOND_EMAIL_RUNBOOK.md` §2 用真实页面按钮补验。

## 需求分析

- **目标**：在真实浏览器页面上推进剧情至同意闸门，验证「不选/自由文本」被 41006 拒绝（原因 ∈ 三枚举、无 41007），「池内同意句」通过后 code=0。
- **改动点**（引用 `docs/project_content.md`）：`tools/french-learner/tests/e2e/vn_gates_consent_ui.sh`（新增）；Runbook 4.5 与 TASK-0131 任务卡状态更新。
- **涉及数据**（引用 `docs/data_content.md`）：`deploy_workbuddy/frontend/js/generated/static-data.js` 的 consent 句式池；`vn_trace`（只读核验）。

## 方案（已确认）

- **实现思路**：复用 `otp_resilient.sh` 登录（A 邮箱），在真实页面 DOM 上点击「开始新的一局 / 记录这句 / 推进剧情 / 同意句按钮」；原生 DOM click + textarea 输入，不直调 RPC、不构造受控 SQL。
- **改动点清单**：
  - 新建 `tests/e2e/vn_gates_consent_ui.sh`：登录 → 自然推进到 41006 → 截图取证 → 选池内同意句复推 → 截图取证 → 判定 PASS/FAIL。
  - 真机通过后更新两个 Runbook 的 4.5 状态与 TASK-0131 任务卡 `[~]`→`[x]`，归档并提交。
- **风险与限制**：
  - 自然剧情若走不到 L2→L3/L3→L4 闸门，按 Runbook 保持 `[~]`，不用受控 SQL 冒充真机。
  - OTP 频控（10min≤3 / 1h≤5）；只发一次码，命中 429 即退不重试。
- **用户确认日期**：2026-12-11

## 子任务

- [ ] 1. 领号 + 写 UI 取证脚本
- [ ] 2. 发码 + 用户提供验证码 + 真机跑 4.5 两组
- [ ] 3. 更新 Runbook/TASK-0131、归档、Git

## 验收标准

- [ ] 验收 1（真机）：不选/自由文本推进返回 `41006`，原因 ∈ `phase_gate_unmet/privacy_scope_blocked/level_insufficient`，全程无 `41007`
- [ ] 验收 2（真机）：选池内同意句 + 同句法语推进返回 `code=0`，trace 落库
- [ ] 验收 3：两组截图 + 结果卡片文本 + Network path/status/code 入档，敏感值零记录
- [ ] 验收 4：Runbook 4.5 与 TASK-0131 更新并归档，Git 提交

## 变更记录

- 2026-12-11 创建：用户要求补齐 4.5 真机 UI，确认 A 邮箱发码。
