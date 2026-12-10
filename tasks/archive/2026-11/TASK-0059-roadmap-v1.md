# TASK-0059 面客建设里程图 v1（大版本主题闭环 + 点亮）

- **状态**：已完成
- **优先级**：中
- **项目**：tools/french-learner
- **创建日期**：2026-11-20
- **完成日期**：2026-11-20

## 原始需求

本产品面客需按大版本进行更新，每个大版本有完整主题的闭环功能，并做项目建设里程图，每次做完一个点亮一个，易于维护。

## 需求分析

- **目标**：面向用户展示一条建设里程图，按大版本组织（每版本一个完整主题闭环），已完成的点亮、规划中的灰态；维护时只改一处常量即可点亮新版本。
- **改动点**（引用 `docs/project_content.md`）：
  - `tools/french-learner/backend/app.py`：新增 `ROADMAP_DEFS` 服务端常量 + `GET /api/roadmap`
  - `tools/french-learner/frontend/index.html`：新增「路线图」Tab + 视图容器
  - `tools/french-learner/frontend/app.js`：`switchView` 支持 roadmap + `renderRoadmap()`
  - `tools/french-learner/frontend/styles.css`：里程图样式（时间轴 + 点亮/灰态）
  - `tools/french-learner/docs/`：版本清单文档（维护入口说明）
- **涉及数据**：无数据库变更；版本定义是服务端常量（唯一维护点）

## 方案（已确认）

> 用户 2026-11-20 确认「方案 A」：独立路线图 Tab + 后端常量 + GET /api/roadmap。

- **实现思路**：版本定义写服务端常量 `ROADMAP_DEFS`（version/title/theme/status/date/features/desc），`GET /api/roadmap` 下发；前端独立 Tab 渲染竖向时间轴，状态 done→点亮（🏅+日期+功能清单）、planned→灰态（不施压、无日期）、active→温和高亮。维护只改 `ROADMAP_DEFS` 一个文件的 `status` 字段即点亮。
- **大版本划分（按主题闭环，已核对归档事实）**：
  - v1.0 重述式口语陪练（对话+纠错+词卡+SM-2）— 已完成 11-17
  - v1.1 读音规则学习（逐词气泡+连读+跟读 ASR）— 已完成 11-19
  - v1.2 分级阅读 + 进度持久化 + 我的成长 — 已完成 11-19
  - v1.3 学习闭环激励（到期调度+成就+画像）— 进行中→本轮收尾点亮 11-20
  - v2.0 CEFR 定级 + DELF/TCF 考级冲刺 — **已完成 11-18**（方案表格原标"待定"系笔误，核对 TASK-0022/0023 归档及前端已有 Tab 后据实归入已完成）
  - v2.1 留存深化（今日小目标/接着上次/趋势）— 规划中
- **改动点清单**：
  - app.py：`ROADMAP_DEFS` + `GET /api/roadmap` → `{items, current_version, done_count, total}`
  - index.html：Tab「🗺️ 路线图」+ `<div id="viewRoadmap">`，脚本版本 v36→v37
  - app.js：`switchView` 加 roadmap 分支 + 进入时拉端点 + `renderRoadmap()`
  - styles.css：`.roadmap-*` 时间轴/点亮/灰态样式，版本 v31→v32
  - `docs/ROADMAP.md`：维护说明（改哪个常量、状态取值、大版本划分原则）
- **风险与限制**：常量改动需重启服务生效（无热加载，原型阶段可接受）；不涉及数据库；离线时保留缓存/降级为空态不造假。
- **用户确认日期**：2026-11-20

## 子任务

- [x] app.py：ROADMAP_DEFS + GET /api/roadmap
- [x] 前端：Tab + 视图 + renderRoadmap + 时间轴样式 + 版本号
- [x] docs/ROADMAP.md 维护说明
- [x] 自测：端点结构、状态点亮、离线降级、零回归
- [x] 真机验收 + 归档 + 看板 + 日志 + git 提醒

## 验收标准

- [x] A1 `GET /api/roadmap` 返回 `{items:[{version,title,theme,status,date,features,desc}], current_version, done_count, total}`（HTTP 实测 done=5,total=6,current=v2.0）
- [x] A2 已完成版本点亮（含日期+功能清单）、规划中灰态（无日期、不施压）——真机实测 6 节点 5 亮 1 灰、灰态无日期
- [x] A3 维护点单一：改 `ROADMAP_DEFS` 一处 status 即切换点亮，前端无需改（见 docs/ROADMAP.md）
- [x] A4 独立 Tab 可进入/退出，不影响其他视图——真机切回 chat 零回归；离线/失败静默降级为空态
- [x] A5 真机浏览器验收：路线图「已点亮 5/6」、首版/末版文案正确、Tab 高亮、视图切换正常
- 语法检查：app.py `ast.parse` OK、app.js `node --check` OK

## 变更记录

- 2026-11-20 创建，用户确认方案 A（独立 Tab + 后端常量）
- 大版本划分据归档事实校正：定级/考级（TASK-0022/0023）实际 11-18 已完成，纳入已完成版本
