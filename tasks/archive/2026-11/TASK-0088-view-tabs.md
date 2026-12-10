# TASK-0088 v1.2 视图化：真 Tab + 首屏降噪

- **状态**：已完成（真机验收通过 + 已归档 2026-11-21）
- **优先级**：高
- **项目**：tools/annual_report_reader
- **创建日期**：2026-11-21
- **完成日期**：

## 原始需求

> 对标市面上的产品，参考哪些成功的设计去布局。目前几个模块的内容都堆在一个页面上，有更好的方法吗？
> 用户从 A/B/C 三档中选 **A 轻量档**（真 Tab 切换 + KPI 7→3 折叠 + 筛选栏收起，数据层零改动，保留全景模式给研究者）。

## 需求分析

- **目标**：解决"六板块 + 7 KPI + 常驻筛选全部同页平铺"的认知过载。根因是 topnav 为锚点跳转（假 Tab），改为真 Tab 一次一视图。
- **改动点**（引用项目地图 `docs/project_content.md`）：
  - `tools/annual_report_reader/h1_2026.html`（单文件分析台：CSS / DOM / JS）
  - `tools/annual_report_reader/selfcheck.py`（新增结构守卫断言）
  - `tools/annual_report_reader/MASTER_PLAN.md`（v1.2 看板点亮）
  - `tools/annual_report_reader/h1_2026_docs/USER_GUIDE.md`（视图切换说明）
- **涉及数据**（引用数据地图 `docs/data_content.md`）：
  - 零改动：六张 CSV、CONTRACT.md、`SNAPSHOT` 数据对象均不动；localStorage 键不变。

## 方案（已确认）

- **实现思路**：
  - 真 Tab：`body.tab-mode section.card[id^=s]{display:none}` + `.tab-on`，topnav 点击 `preventDefault` 后只切换当前板块；全景按钮一键移除 `tab-mode` 恢复六板块（专家双速）。
  - KPI 折叠：后 4 张加 `.kpi-extra` 默认隐藏，`.kpi-expanded` 展开；保留 3 张 hero（覆盖公司数/合计营收/合计净利）。
  - 筛选收起：`.globalbar.folded` 隐藏 `.row` 与 `.bar-actions`，点「展开筛选」展开；`sync-status` 诚实提示保留。
  - 全部纯前端，不动数据层；与 v1.1 的 `beginner-mode` 共存（新手模式仍隐藏这些区块）。
- **改动点清单**：
  - `h1_2026.html`：CSS 视图化规则 + viewbar（全景入口）+ kpi-extra + 筛选 fold-toggle + JS `applyTab`/`initView`
  - `selfcheck.py`：新增 ≥4 项结构断言
  - `MASTER_PLAN.md` / `USER_GUIDE.md`：登记 v1.2
- **风险与限制**：
  - 跳过引导后进入 Tab 视图（仅 s1）而非原六板块——这是 A 档预期行为，全景入口可恢复；需同步修正 v1.1 的 A3 表述。
  - 全景模式与 Tab 模式互斥，切 Tab 时自动退出全景。
- **用户确认日期**：2026-11-21（选项「先做 A 轻量 (推荐)」）

## 子任务

- [x] 1. `h1_2026.html` 加 CSS 视图规则（tab-mode / kpi-extra / folded / viewbar）
- [x] 2. DOM：topnav 后加 viewbar；KPI 后 4 张加 class；globalbar 加 fold-toggle
- [x] 3. JS：`viewApplyTab` + 改 topnav click 接 `viewSelect` + `viewInit`（含 localStorage 记住 Tab/全景状态）
- [x] 4. `selfcheck.py` 加断言并跑通（原 36 项 + 新增 20 → 56 项全过）
- [x] 5. 浏览器真机验收 Tab/KPI/筛选/全景/刷新保留
- [x] 6. 文档同步（MASTER_PLAN / USER_GUIDE / 两张地图）+ 归档

## 验收标准

> `[x]` 已完成并真机验收 / `[~]` 开发完成或自测通过、待真机 / `[ ]` 未完成。

- [x] A1 默认进入 Tab 视图：仅显示 s1，其余 5 板块 `display:none`；点 topnav 任一切换且 hash 保持空（真机：跳过引导后 s1=block/s2=none；点③后 s1=none/s3=block、hash=""）— 真机验收通过
- [x] A2 「全景模式」一键恢复六板块全展开；再点「Tab 视图」回到单板块；刷新后模式保留（真机：pano 时 tab=false 且 s1/s2/s6 全 block；回 Tab+点③刷新后 s3=block、hint 正确）— 真机验收通过
- [x] A3 KPI 默认 3 张，点「更多指标」展开至 7 张（真机：kpi-extra display none→block）— 真机验收通过
- [x] A4 全局筛选默认收起，点「展开筛选」展示完整工具栏（真机：row none→flex、actions flex、按钮文案更新）— 真机验收通过
- [x] A5 `python selfcheck.py --check-only` 56 项全过（原 36 + 新增 20）；内联 JS `node --check` exit=0（自测通过）
- [x] A6 六张 CSV 与 CONTRACT.md 零改动（`git diff` 空）；页面零外链（grep 空）；CRLF 无孤立 LF（自测通过）
- [x] A7 v1.1 引导回归：清档后新手模式仍生效（s1=none、viewbar=none、quiz 存在）；跳过引导进 Tab 视图（真机验收通过）
- [x] A8 MASTER_PLAN / USER_GUIDE / 两张地图同步（自测通过）

## 变更记录

- 2026-11-21 创建；用户对标市面产品后选 A 档轻量改造，方案当场确认。
- 2026-11-21 完成：56 项自检全过 + 浏览器真机 8 项全验；数据层零改动。视图偏好新 localStorage 键 `arr_view_state` 已登记数据地图。
- 偏差说明：v1.1 的「跳过引导恢复六板块」改为「进入 Tab 视图」（A 档预期），全景入口可一键恢复旧视图，已在 USER_GUIDE 同步。
