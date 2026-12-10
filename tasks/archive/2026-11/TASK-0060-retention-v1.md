# TASK-0060 留存激励 v1：今日小目标 + 接着上次 + 微进步 + streak 正向

- **状态**：已完成
- **优先级**：中
- **项目**：tools/french-learner
- **创建日期**：2026-11-20
- **完成日期**：2026-11-20

## 原始需求

继续做下个功能（路线图 v2.1 留存深化）。用户确认：钩子用「打开即弹的温和浮层」；「微进步」卡这版一起做、复用现成数据。

## 需求分析

- **目标**：无外部压力，靠"成长可见 + 每天一点点 + 温和召唤"吸引回来。落地 UX_PROGRESS_PLAN §D 四个验收点。
- **改动点**（引用 `docs/project_content.md`）：`tools/french-learner/backend/db.py`、`backend/app.py`、`frontend/app.js`、`frontend/index.html`、`frontend/styles.css`、`docs/ARCHITECTURE.md`
- **涉及数据**（`docs/data_content.md`）：`backend/data/yaya.db`（SQLite，只读聚合，零新表/字段）→ 本版加 `retention_dismissed` localStorage 键（前端），不落库

## 方案（已确认）

- **实现思路**：后端新增一个聚合端点 `GET /api/retention`，纯读现有表返回 `{continue_last, daily_goals, streak, micro_progress}`；前端成长页加「今日小目标」+「微进步」两卡，首页打开即弹温和浮层展示"接着上次"钩子（可点跳阅读、可关闭，当天不再弹）；所有失败静默降级、文案禁负面词。
- **改动点清单**：
  - `backend/db.py`：+`get_retention()` 聚合查询（今日/本周/上周日期过滤，streak 直接读 users）
  - `backend/app.py`：+`GET /api/retention`（无参数，50001 兜底）+ ARCHITECTURE 端点表登记
  - `frontend/app.js`：state.retention + renderGrowth 两卡 + 打开即弹浮层 + 版本号 v37→v38
  - `frontend/index.html`：浮层容器 + css/js 版本号（css v32→v33）
  - `frontend/styles.css`：两卡 + 浮层样式
- **风险与限制**：
  - "今日/本周"按 UTC 日过滤（与 now_iso 一致），非北京时间——原型阶段可接受
  - 当前库真实数据已清空，真机验收需临时造数据，验完清理恢复
  - 浮层与 onboarding 冲突：onboarding 优先（首次引导未完成不弹留存钩子）
- **用户确认日期**：2026-11-20

## 子任务

- [x] db.py 新增 get_retention() 聚合（continue_last / daily_goals / streak / micro_progress）
- [x] app.py 新增 GET /api/retention + ARCHITECTURE 端点登记
- [x] 前端成长页两卡（今日小目标 / 微进步）+ 版本号
- [x] 前端打开即弹浮层（接着上次钩子 + 当天不重复 + onboarding 优先）
- [x] 自测：端点结构、四项口径、幂等、跨天规则、真机 + 零回归
- [x] 归档 + 看板 + 日志 + 地图 + git 提醒

## 验收标准

- [x] A1 `GET /api/retention` 返回 `{continue_last, daily_goals:{read,review,chat 各 done+count}, streak:{days,tone}, micro_progress:{...}}`，零硬编码
- [x] A2 "接着上次"来自真实 last_read，无数据则不弹钩子；文案无负面词
- [x] A3 今日小目标 3 项计数随真实行为变化；完成有正反馈、未完成无焦虑（走查零负面词）
- [x] A4 streak 跨天规则实测：同日不涨 / 隔日 +1 / 断签回 1（复用 update_user_activity，验算不改）
- [x] A5 打开即弹浮层：有 last_read 时弹、关闭后当天不再弹、onboarding 未完成时不抢弹；真机零回归
- [x] A6 微进步卡本周 vs 上周词数/阅读数 + 等级趋势来自真实数据；真机验收（agent-browser）

## 变更记录

- 2026-11-20 创建，按 UX_PROGRESS_PLAN §D 契约，方案经用户确认（浮层钩子 + 微进步一起做）
- 2026-11-20 实测口径：造 3 卡复习+1 篇阅读 → read/review 目标 done 翻转；streak 同日5→5/隔日5→6/断签5→1；验后全恢复
- 2026-11-20 真机浮层：文案「又见面啦…慢慢来就好」、点接着读跳《在面包店》、当天不再弹、onboarding 优先、两卡渲染正确
- 副作用清理：renderGrowth 调 achievements 又解锁 4 成就+80XP，已恢复（成就表空、xp=140）
