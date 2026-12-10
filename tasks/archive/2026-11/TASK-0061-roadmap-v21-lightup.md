# TASK-0061 路线图 v2.1 点亮（留存深化闭环）

- **状态**：已完成
- **优先级**：低
- **项目**：tools/french-learner
- **创建日期**：2026-11-20
- **完成日期**：2026-11-20

## 原始需求

继续完成未完成的任务。路线图 v2.1「留存深化」的功能（今日小目标 / 接着上次 / 成长趋势）已由 TASK-0060 完成，但 `ROADMAP_DEFS` 里仍为 `planned`，需按既定维护方式点亮。

## 需求分析

- **目标**：把 v2.1 从灰态 planned 改为 done + 完成日期，让面客里程图如实反映"已完成 6/6"。
- **改动点**：`tools/french-learner/backend/app.py`（ROADMAP_DEFS 一处 constant）、`docs/ROADMAP.md`（版本清单表同步）
- **涉及数据**：无数据库变更（纯常量，前端只读 GET /api/roadmap）

## 方案（既定维护方式，无需重设计）

- **实现思路**：遵循 `docs/ROADMAP.md`「点亮一个新版本 3 步」：改 status→done、填 date→2026-11-20、重启服务。前端零改动、零数据库迁移。
- **改动点清单**：
  - `backend/app.py`：ROADMAP_DEFS 中 v2.1 的 status `planned→done`、date `None→"2026-11-20"`
  - `docs/ROADMAP.md`：版本清单表 v2.1 行同步为 done / 2026-11-20
- **风险与限制**：常量进程内缓存，必须重启服务才生效（无热加载）
- **用户确认日期**：2026-11-20（沿用路线图方案 A 既定维护方式）

## 子任务

- [x] 改 ROADMAP_DEFS v2.1 status/date + ROADMAP.md 清单表
- [x] 重启服务 + 端点验证 done_count=6
- [x] 真机验收路线图 6/6 全亮 + 零回归
- [x] 归档 + 看板 + 日志 + git 提醒

## 验收标准

- [x] A1 `GET /api/roadmap` 返回 done_count=6, total=6, current_version=v2.1
- [x] A2 真机路线图 6 节点全 done 点亮、v2.1 显示日期 2026-11-20、无灰态
- [x] A3 切回对话视图零回归、无前端报错
- [x] A4 归档 + 看板 + 日志同步

## 变更记录

- 2026-11-20 创建，按 docs/ROADMAP.md 既定维护方式点亮 v2.1
- 2026-11-20 实测：端点 done_count 6/6、current=v2.1；真机「已点亮 6/6」6 节点全亮、v2.1 日期正确、切回 chat 零回归
