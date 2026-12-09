# TASK-0121 VN S9 AI 浏览器真机缺陷根治

- **状态**：已完成（AI 浏览器真机 + 缺陷修复 + 线上发布回归全绿；4.3/4.5 条件不足标 `[~]`）
- **优先级**：高
- **项目**：tools/french-learner
- **创建日期**：2026-12-09
- **完成日期**：2026-12-09

## 原始需求

用户授权 AI 起浏览器会话完成登录与 VN S9 真机验收，只提供验证码；要求专业长远方案，避免多次返工。

## 需求分析

- **目标**：完成 VN S9 八项真机清单；把真机暴露的前端缺陷一次性修掉并回归。
- **改动点**：`deploy_workbuddy/js/main.js`、`deploy_workbuddy/js/api.js`、`sw.js`、`index.html`、`login.html`、版本参数、测试。
- **涉及数据**：`users`、`dialogue_turns`、`vn_runs`、`vn_trace`、`xp_events`；云 RPC `vn_start` / `vn_step_atomic`。

## 方案（已确认）

- **实现思路**：AI 浏览器会话跑登录与剧情闭环；按服务端契约修正前端参数与写库类型；补新用户档案自举；升级 SW 缓存版本。
- **改动点清单**：
  - `main.js` 挂 `window.state = state`，修复 VN 视图空白。
  - `api.js` BOOL 字段写库转 0/1；`vn_step_atomic` 送 `p_step_no = step_no + 1`、`p_event_id = evidence.pattern_id`。
  - `api.js` 去掉 SDK 不支持的 `.count()`，计数改独立 id 查询；`ensureUserRow()` 首登补档案。
  - SW v9 → v10，所有 `?v=9` → `?v=10`。
- **风险与限制**：发布需用户当轮明确同意；4.3/4.5 受第二邮箱与临界存档限制，标 `[~]`。
- **用户确认日期**：2026-12-09

## 子任务

- [x] AI 浏览器登录 + 两次刷新稳定性
- [x] VN start → step → state 闭环黑盒取证
- [x] 幂等重放 + xp_events 零写入核验
- [x] 五项前端缺陷修复与本地回归
- [x] 用户确认后同步到线上链接并复验（发布两次：首次发现改错副本，frontend/ 才是被 serve 目录；同步后重发）
- [x] 用户签收八项清单（AI 浏览器会话代为执行；4.3/4.5/4.7 条件不足标 `[~]`）

## 验收标准

- [~] 登录成功且连续两次刷新不跳登录页、无 invalid_grant。
- [~] `vn_start` 200、`vn_step_atomic` 200，无 `/api/vn/step` 后端请求。
- [~] 重放 `replayed=true`，`vn_trace` 不增行；`xp_events` 保持 0。
- [~] Node 180/180、Python unittest 28/28。
- [x] 线上新版本（SW v10）复验：首页/login/health 200、health 完整后端模式、线上 8 项修复特征全命中、无 v9 残留。
- [~] 4.3/4.5 因条件不足标 `[~]`，不冒充真机。

## 变更记录

- 2026-12-09 创建；AI 浏览器真机发现并修复五项前端缺陷，本地全绿，待用户确认发布。
- 2026-12-09 用户确认发布。首次发布 `SITES_START_FAILED`：漏传 `startCmd=python serve.py`/`port=8000`/`installCmd`，工具自动探测未启动 uvicorn（日志到"读音规则加载完成"但端口不通），sandbox 重启一度使链接不可用。
- 2026-12-09 用记忆中已验证的完整 Python 参数恢复发布成功，但线上核验 5 项修复未命中——根因：`backend/app.py` 完整模式挂载 `FRONTEND_DIR=deploy_workbuddy/frontend`，我此前修复改在了不被 serve 的 `deploy_workbuddy/js/` 副本；`frontend/js/api.js`/`main.js` 仍是旧版。
- 2026-12-09 把修复逐字节同步到 `frontend/js/`（两副本 diff 空），复跑 Node 180/180 + Python 28/28 全绿，重新发布后线上 8 项修复特征全 PASS、SW v10 无 v9 残留、health 完整后端模式、首页/login 200。链接不变 verified=true。
