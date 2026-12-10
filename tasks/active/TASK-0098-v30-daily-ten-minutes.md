# TASK-0098 v3.0 每天十分钟（今日任务 + 成长闭环）

- **状态**：已完成
- **优先级**：高
- **项目**：tools/annual_report_reader
- **创建日期**：2026-11-22
- **完成日期**：2026-11-22

## 原始需求

用户 2026-11-22「继续开发」。承接 MASTER_PLAN.md 已确认版本路线：v1.1→v2.1 均已合并点亮，下一站 Wave3 v3.0「每天十分钟」（MASTER_PLAN 第 28、52、105-108 行已定义详案与验收草案）。

## 需求分析

- **目标**：给零基础用户回访理由，把已交付的读公司/概念卡/行业地图/规则问答串成每日闭环；用真实行为喂成长反馈，不造假值、不引入账号体系。
- **改动点**（引用项目地图 `docs/project_content.md`）：
  - `tools/annual_report_reader/h1_2026.html`：新增 `DailySystem` 独立 IIFE + `#daily-card`；在既有埋点处做最小侵入调用；路线图 v3.0 点亮。
  - `tools/annual_report_reader/selfcheck.py`：追加 v3.0 结构断言。
  - `tools/annual_report_reader/h1_2026_docs/USER_GUIDE.md`：补 v3.0 使用说明。
  - `MASTER_PLAN.md` / 两张地图 / `docs/lessons.md`：收尾同步。
- **涉及数据**（引用数据地图 `docs/data_content.md`）：
  - 只读 `SNAPSHOT` 与 `CONCEPTS`；新增 localStorage 键 `arr_daily_state`（无账号、无网络上传）。六张 CSV 与 CONTRACT.md 零改动。

## 方案（已确认）

> 依据 MASTER_PLAN.md 第 32-41 行定稿设计决策 + 第 105-108 行 v3.0 详案；用户 2026-11-21 确认版本路线，2026-11-22 指示继续开发。

- **实现思路**：单文件内新增 `DailySystem` IIFE，与现有 `ConceptSystem`/`IndustryMap`/`CompanyStory` 并列；今日 3 任务（读 1 家 / 复习 1 张 / 问 1 次）+ XP/连续天数/6 成就 + 六维 SVG 雷达（手绘，零外链）。行为埋点最小侵入：抽屉打开、SM-2 评分、规则问答命中、行业 checklist 勾选。断签不清 XP，只把连续天数重置，次日完成首个任务从 1 重新计。
- **改动点清单**：
  - HTML：路线图 v3.0 节点 done + 下一站 v3.1；`#daily-card` 卡（任务行 + 雷达 + 成就）。
  - CSS：`.daily-card` 系列样式（沿用现有色板与 CRLF 行尾）。
  - JS：`DailySystem`（状态 `arr_daily_state`、local 日期防 UTC 时区误判、任务/成就/雷达渲染）；`drawerOpen`/`ConceptSystem`/`CompanyStory`/`IndustryMap` 各加 1 行埋点；`init()` 加 `DailySystem.init()`。
  - 概念卡补 2 张 A 级「市盈率 PE」「市净率 PB」纯概念卡（本快照无 EPS/每股净资产字段，按不编造不给数字），为雷达「估值常识」维提供真实复习来源。
  - selfcheck 新增 ≥10 条 v3.0 断言；USER_GUIDE 新增第 8 节。
- **风险与限制**：
  - 只追踪学习习惯，不追踪投资收益；不预测涨跌、不给买卖点、不做排行攀比。
  - localStorage 可能被浏览器清理；清理后从零开始，不提示「数据丢失」制造焦虑。
  - 雷达六维均来自真实行为/真实复习状态，无 FALLBACK 假值；未开始即全 0。
  - 断签不惩罚措辞写进卡片文案；XP 永不清零。
- **用户确认日期**：2026-11-21（MASTER_PLAN 版本路线与 v3.0 详案）+ 2026-11-22（继续开发指令）

## 子任务

- [x] 刷新上下文（MASTER_PLAN / selfcheck / HTML 行号 / 领号）
- [x] 领号 TASK-0098 + 登记看板与 task_state
- [x] 实现 #daily-card（HTML/CSS）与路线图点亮
- [x] 实现 DailySystem IIFE（任务 / streak / XP / 成就 / 雷达 / 持久化）
- [x] 四处最小埋点 + init 接线
- [x] 补 2 张估值概念卡
- [x] 扩展 selfcheck 并通过（含 CRLF、node --check）— 126 → 152 项全过
- [x] 真机冒烟（同会话：完成任务 → reload → 读状态）— XP 10/20/35、三任务 done、雷达真实值、断签后 XP 35 保留均通过
- [x] 文档/地图/经验/任务归档同步

## 验收标准

- [ ] 新用户首次打开看到 3 个明确待办；完成任一任务后刷新仍保留当日完成态
- [ ] 任务 → XP → 成就 → 路线图点亮全链路可走通；断签后 XP 不清零、连续天数重新起算
- [ ] 六维雷达数值均来自真实行为或 `arr_concept_srs`/checklist，无假值；全 0 时显示空态说明
- [ ] selfcheck 全过（含新增 ≥10 条 v3.0 断言、CRLF、node --check exit=0）；CSV/CONTRACT 零改动
- [ ] 单文件无外部依赖；localStorage 键登记进数据地图

## 变更记录

- 2026-11-22 创建并开工（TASK-0098）
