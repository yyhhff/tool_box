# TASK-0062 使用反馈收集入口 v1

- **状态**：已完成
- **优先级**：中
- **项目**：tools/french-learner
- **创建日期**：2026-11-20
- **完成日期**：2026-11-20

## 原始需求

增加使用反馈收集入口，用于确定之后的版本优化功能。

## 需求分析

- **目标**：给用户一个低摩擦、不打断的反馈入口；反馈结构化落库并可汇总，作为后续版本（尤其 v3.0）优化方向的决策依据，与面客建设里程图形成「用户声音 → 版本规划」回路。
- **改动点**（引用项目地图 `docs/project_content.md`）：french-learner 前端页脚/浮层、后端 API 与数据层、决策文档。
- **涉及数据**（引用数据地图 `docs/data_content.md`）：yaya.db 新增 `feedback` 表（用户反馈，含方向分类 + 文字建议 + 时间）。

## 方案（已确认）

> 2026-11-20 会话确认：页脚低调按钮 + 方向选择+文字建议 + 汇总端点+决策文档。

- **实现思路**：
  - 入口：页脚「💌 说说想法」小按钮，点开浮层表单（与「🌱 重温引导」并排），不占 Tab、不打开即弹。
  - 表单：预设方向单选（口语陪练/分级阅读/读音规则/复习调度/考级冲刺/其他）+ 文字建议 textarea + 可选联系方式（不强制）。提交写库。
  - 决策侧：`GET /api/feedback/summary` 按方向聚合计数 + 最近反馈；`docs/FEEDBACK.md` 写明「规划新版本先看汇总」。
- **改动点清单**：
  - db.py：新增 `feedback` 表（DDL）+ `submit_feedback()` / `get_feedback_summary()`。
  - app.py：`POST /api/feedback` + `GET /api/feedback/summary`；ARCHITECTURE 端点表登记。
  - 前端：页脚按钮 + 反馈浮层表单 + renderFeedback；版本号递增。
  - `docs/FEEDBACK.md`（新建）：唯一决策说明（规划版本先看汇总端点）。
- **风险与限制**：
  - 原型阶段 user_id 固定 1；反馈含用户自由文本，汇总端点不做鉴权（原型后续若面客需加管理端鉴权）。
  - 方向分类为预设枚举，避免自由文本难聚合；「其他」兜底。
- **用户确认日期**：2026-11-20

## 子任务

- [x] db.py：feedback 表 + submit_feedback / get_feedback_summary / feedback_categories
- [x] app.py：GET /api/feedback/categories + POST /api/feedback + GET /api/feedback/summary + ARCHITECTURE 登记
- [x] 前端：页脚按钮 + 反馈浮层表单 + 版本号（js v39 / css v34）
- [x] docs/FEEDBACK.md 决策文档
- [x] 自测：提交/汇总口径、方向聚合、参数校验、空库、零回归
- [x] 真机验收 + 归档 + 看板 + 日志 + 地图 + git 提醒

## 验收标准

- [x] A1 `POST /api/feedback` 写入成功，返回 feedback id；`category` 越界返回 40001；空 content 返回 40001。
- [x] A2 `GET /api/feedback/summary` 返回 `{total, by_category:[{category,count}], recent:[...]}`；按方向计数准确、空库时 total=0 不报错。
- [x] A3 方向聚合口径：同一分类多条累加正确；非法分类不入库。
- [x] A4 真机：页脚「💌 说说想法」按钮打开浮层，选方向+填建议提交后写入；关闭/遮罩/Escape 可退出；提交后温和确认文案。
- [x] A5 零回归：切各视图正常、存档数据未污染（测试数据验完清理）。
- [x] A6 决策文档 `docs/FEEDBACK.md` 存在并写明规划新版本先看汇总端点。

## 变更记录

- 2026-11-20 创建，方案经用户确认（页脚按钮 + 方向+文字 + 汇总端点+决策文档）
- 2026-11-20 补 `GET /api/feedback/categories`：方向列表前后端单一数据源（前端懒拉+本地兜底），比方案多一个只读端点
- 2026-11-20 真机进成长页再次触发成就懒计算 +80XP（历史踩坑），清理时连成就表+xp 一并恢复基线
