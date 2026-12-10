# TASK-0057 SM-2 到期调度：待复习队列端点 + 前端到期入口

- **状态**：已完成
- **优先级**：中
- **项目**：tools/french-learner
- **创建日期**：2026-11-20
- **完成日期**：2026-11-20

## 原始需求

继续开发。工作日志与画像任务收尾均明确下一项为「SM-2 到期调度（list_due_reviews + GET /api/review/due）」；`UX_PROGRESS_PLAN.md` §5.2 已冻结契约。

## 需求分析

- **目标**：把已有的 SM-2 引擎真正跑起来——提供「列出到期卡片」的查询能力，前端复习入口按到期队列复习（不再盲取全部生词卡）。
- **改动点**（引用项目地图 `docs/project_content.md`）：
  - `tools/french-learner/backend/db.py`：新增 `list_due_reviews` / `count_due_reviews`
  - `tools/french-learner/backend/app.py`：新增 `GET /api/review/due`
  - `tools/french-learner/frontend/app.js` + `index.html`：复习入口接入到期队列，版本号递增
  - `tools/french-learner/docs/ARCHITECTURE*.md`：接口登记（如有 API 表）
- **涉及数据**（引用数据地图 `docs/data_content.md`）：
  - `yaya.db` 的 `review_logs`（读 next_due）+ `word_cards`（读词面），零新增字段/表

## 方案（已确认）

> 方案源自用户此前认可的开发计划 `UX_PROGRESS_PLAN.md` §5.2（架构师冻结契约），本轮用户指令「继续开发」即按此推进。

- **实现思路**：复用 `srs.schedule()` 与 `review_logs.next_due`、复用 WordCard 出参与既有 `POST /api/cards/{id}/review` 写入路径；只新增查询层与触达层。契约：`list_due_reviews(user_id, now, limit, offset)` = `SELECT r JOIN c WHERE c.user_id=? AND r.next_due<=? ORDER BY r.next_due,r.id LIMIT ? OFFSET ?`，出参 = WordCard + review_state；`GET /api/review/due` → `{items, total, today_count}`，默认 limit 20（架构师 §5.2 明确 20，正文举例 10 以 §5.2 边界为准），温和分页、不推送。
- **改动点清单**：
  - db.py：`count_due_reviews(user_id, now)` + `list_due_reviews(user_id, now, limit, offset)`
  - app.py：`GET /api/review/due`（limit/offset 校验：limit 1..100 默认 20，offset>=0 默认 0）
  - app.js：`openReview()` 在线改拉 `GET /api/review/due` 的 items 作队列，离线仍用 `state.cards.slice()`；完成后刷新 profile 让「今日想见你」归零；无到期温和空态
  - index.html：js 版本号 v34→v35
- **风险与限制**：单用户 user_id=1；到期判定用 UTC now（`now_iso`）；不引入 FSRS、不加推送/红点、不做倒计时。
- **用户确认日期**：2026-11-20

## 子任务

- [x] db.py 新增 count_due_reviews / list_due_reviews
- [x] app.py 新增 GET /api/review/due（参数校验 + 出参）
- [x] 前端 openReview 接入到期队列 + 空态 + 版本号
- [x] 自测：接口返回结构、分页、复习后 next_due 推进、前端零回归
- [x] 归档 + 看板 + 日志 + git 提醒

## 验收标准

- [x] A1 `GET /api/review/due` 返回 `{items,total,today_count}`，items 每项含 WordCard 字段 + review_state（HTTP 实测 limit=2 结构正确）
- [x] A2 待复习数 = 成长页 `due_cards_count`（同一口径 `next_due <= now`），误差 0（实测 count_due=profile due=52）
- [x] A3 复习 `POST /api/cards/{id}/review` 后该卡 next_due 推进（11-17→11-21），移出到期队列（due 52→51），测试数据已恢复
- [x] A4 limit/offset 分页有效（offset=2 返回 id=3）；limit=0/abc、offset=-1 均返回 40001
- [x] A5 前端在线走到期队列（进度 1/20，首词 un café）、离线回退全量（1/52）、无到期温和空态「今天没有想见你的词」
- [x] A6 真机浏览器验收（agent-browser）：以上前端三态均实测通过
- 语法检查：app.py/db.py `ast.parse` OK、app.js `node --check` OK

## 变更记录

- 2026-11-20 创建，按 UX_PROGRESS_PLAN §5.2 冻结契约实施；零新增表/字段、不重写 SM-2
- 端点默认 limit 取 §5.2「架构师明确」的 20（正文举例 10 以边界节为准）
