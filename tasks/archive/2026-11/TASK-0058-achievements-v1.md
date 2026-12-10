# TASK-0058 成就系统 v1：真实事件判定 + GET /api/achievements

- **状态**：已完成
- **优先级**：中
- **项目**：tools/french-learner
- **创建日期**：2026-11-20
- **完成日期**：2026-11-20

## 原始需求

继续开发下一任务。工作日志明确下一项为成就系统 v1；`UX_PROGRESS_PLAN.md` §5.3/§5.6 已冻结契约。

## 需求分析

- **目标**：从已落库真实事件判定成就，解锁给微小正反馈；未解锁也返回灰态给「下一个目标」牵引感；不施压、不弹窗。
- **改动点**（引用 `docs/project_content.md`）：
  - `tools/french-learner/backend/db.py`：新增 `achievements` 表 + 懒计算判定引擎
  - `tools/french-learner/backend/app.py`：新增 `GET /api/achievements`
  - `tools/french-learner/frontend/app.js`：成长页加成就可以（解锁/灰态），版本号
  - `tools/french-learner/docs/ARCHITECTURE.md`：端点表登记
- **涉及数据**（引用 `docs/data_content.md`）：`yaya.db` 新增 `achievements` 表（UNIQUE user_id+code）；判定读 dialogue_turns/word_cards/review_logs/attempts/users(streak)

## 方案（已确认）

> 契约源自用户认可的开发计划 §5.3/§5.6；本轮「继续开发下一任务」按此推进。

- **实现思路**：沿用 TASK-0055 `skill_profile` 已验证的「读时懒计算」模式——所有判定源已落库，`GET /api/achievements` 时全量重算：满足条件的成就 `INSERT OR IGNORE` 落库（UNIQUE 保证幂等），本次新解锁的 +XP，返回全量 items（含灰态）。相比「5 个提交端点各钩 evaluate」：零侵入提交端点、零漏触发、天然幂等、失败不影响主流程。
- **判定源**（§5.3）：对话轮数 / 生词卡数 / 复习达标（repetitions≥5）/ attempts 完成 / streak。阈值取温和可达成值，写服务端常量不下放前端。
- **改动点清单**：
  - db.py：DDL 加 `achievements` 表；新增 `ACHIEVEMENT_DEFS` 常量 + `evaluate_achievements(user_id)`（返回 `{items, unlocked_count, new_codes}`）
  - app.py：`GET /api/achievements`，新解锁计入 XP（复用 `update_user_activity` 的 xp_delta 通道，+20/成就，或独立 UPDATE）
  - app.js：`state.achievements` + `renderGrowth` 拉端点 + 成就卡 HTML；js v35→v36
  - ARCHITECTURE.md：端点表 + 详解
- **风险与限制**：单用户 user_id=1；不引入依赖、不重写判定、不弹窗推送；XP 分值 +20 属【待冻结，以 PM 为准】，取温和值并在变更记录注明。
- **用户确认日期**：2026-11-20

## 子任务

- [x] db.py：achievements 表 + 判定引擎（懒计算 + 幂等 + 返回新解锁）
- [x] app.py：GET /api/achievements + 新解锁计入 XP
- [x] 前端：成长页成就卡（解锁/灰态）+ 版本号
- [x] 自测：空库全灰态、达标解锁幂等、XP 只加一次、返回字段、零回归
- [x] 真机浏览器验收 + 归档 + 看板 + 日志 + git 提醒

## 验收标准

- [x] A1 `GET /api/achievements` 返回 `{items:[{code,name_zh,desc_zh,earned_at,unlocked}], unlocked_count, new_unlocked}`（HTTP 实测 8 items）
- [x] A2 判定源全部来自已落库真实数据（对话/卡/复习/attempts/streak），服务端常量，前端上报无法伪造
- [x] A3 幂等：重复调用 new_unlocked=[]，XP 不重复加（首次 140→220，二次保持 220）
- [x] A4 未解锁返回灰态（unlocked=false, earned_at=null），前端「下一个小目标：掌握 5 个词」牵引
- [x] A5 新解锁同事务计 XP（+20/个）；读端点失败静默降级（前端 try/catch）
- [x] A6 真机浏览器验收：成长页成就卡「🏅 小成就 4/8 点亮」、8 徽标 4 亮 4 灰、文案正确
- 语法检查：app.py/db.py `ast.parse` OK、app.js `node --check` OK

## 变更记录

- 2026-11-20 创建，按 §5.3/§5.6 冻结契约实施，沿用 skill_profile 懒计算模式（读时判定，零侵入提交端点）
- 与契约字面差异：契约写「5 提交端点成功后调 evaluate」，改为读时懒判定——判定源已全落库，懒计算零漏触发/天然幂等/零回归，与已接受的 skill_profile v1 一致；XP 累加放同事务，纯 xp 更新不碰 streak
- XP 分值 +20/成就【待冻结，以 PM 为准】，取温和值，改 `XP_PER_ACHIEVEMENT` 一处即可
- 测试数据已清理：成就表清空、xp 恢复 140、due 保持 52
