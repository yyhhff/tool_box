# TASK-0089 公司详情侧滑抽屉（v1.3）

- **状态**：已完成（真机验收通过 + 已归档 2026-11-21）
- **优先级**：高
- **项目**：tools/annual_report_reader
- **创建日期**：2026-11-21
- **完成日期**：

## 原始需求

> 好吧继续开发。（承接上一轮 B 档方案：给分析台加公司详情侧滑抽屉，补齐"从数字到理解"的钻取链路。）

## 需求分析

- **目标**：点表格中的公司名 → 右侧滑出该公司档案，榜单留在原位不丢上下文；只用 SNAPSHOT 已有字段，缺失显示"待填"，不编造。
- **改动点**（引用项目地图 `docs/project_content.md`）：
  - `tools/annual_report_reader/h1_2026.html`：CSS 抽屉样式 + 抽屉 DOM + JS 渲染/绑定
  - `tools/annual_report_reader/selfcheck.py`：结构守卫断言
  - `tools/annual_report_reader/MASTER_PLAN.md` / `h1_2026_docs/USER_GUIDE.md`：登记 v1.3
- **涉及数据**（引用数据地图 `docs/data_content.md`）：
  - 零改动：六张 CSV、CONTRACT.md、`SNAPSHOT` 数据对象；抽屉只读 `DATA` 内存表。

## 方案（已确认）

> 承接上一轮用户选 B 档后的"继续开发"，方案边界沿用上轮确认：抽屉内容只用已有字段、不动数据层。

- **实现思路**：
  - 覆盖范围：仅 market / growth / compare / watch 四个含 `code`/`name` 的板块；chain（环节汇总）、macro（宏观指标）无公司主体，不接抽屉。
  - 触发：`renderAll()` 后用事件委托给四个表格加点击（读行内公司代码 → 从 `DATA[板块]` 找原始记录），不修改四个 render 函数。
  - 抽屉：右侧滑入面板 + 遮罩；内容 = 身份（代码/名称/产业链/环节/行业）+ 核心指标（营收/净利/同比/扣非/现金流/ROE/毛利率/资产负债率，缺失"待填"）+ 口径说明（asOf/source/半年报累计非年化）+ "在总榜查看"跳转。
  - 关闭：关闭按钮 / 遮罩点击 / Esc 三路径；打开时焦点入抽屉，关闭回原处。
- **改动点清单**：
  - `h1_2026.html`：`.drawer-*` CSS + `<div id="company-drawer">` + `drawerOpen/drawerClose/drawerBind` + `renderAll` 后挂行点击
  - `selfcheck.py`：新增 ≥5 项断言
  - `MASTER_PLAN.md` / `USER_GUIDE.md` / 两张地图：登记 v1.3
- **风险与限制**：
  - 行点击委托依赖表格行含 code 文本；若某板块 code 列缺失则不响应（显示"该板块不支持档案"提示）。
  - compare 表部分字段来自行情快照（价/资金流/技术信号），抽屉只展示财务指标 + 标注快照时点，不混算口径。
  - 抽屉不引入框架、不新增外部依赖；保持单文件离线。

## 子任务

- [x] 1. CSS：抽屉面板/遮罩/内容区样式
- [x] 2. DOM：抽屉容器 + 关闭按钮 + 内容占位
- [x] 3. JS：`drawerOpen/drawerClose/drawerInit`（只读 DATA）+ 事件委托 + 三路径关闭 + 跨板块优先当前板块
- [x] 4. selfcheck 加断言（56→74 项，含"不新增外链/不动数据层/待填/三路径"守卫）
- [x] 5. 真机验收：四板块可打开、三路径关闭、口径/待填正确、与 Tab/全景/引导共存
- [x] 6. 文档同步 + 归档

## 验收标准

> `[x]` 已完成并真机验收 / `[~]` 开发完成或自测通过、待真机 / `[ ]` 未完成。

- [x] A1 四板块点行开抽屉（真机：market 工商银行/Growth 江波龙/compare 长鑫科技/watch 中国人寿均打开；chain/macro 的 data-dw-code 行数=0，不响应）— 真机验收通过
- [x] A2 缺失字段显示"待填"（真机：工商银行产业链/环节/行业/扣非/ROE 均"待填"，非 0）；口径标注 2026H1 累计 + source/asOf；watch 显示"预增"、compare 显示行情快照段并标注口径不同 — 真机验收通过
- [x] A3 三路径关闭（关闭按钮/遮罩/Esc）均生效；关闭后 Tab 模式不变（真机：hash=""、s1=block/s2=none）— 真机验收通过
- [x] A4 与 v1.1/v1.2 共存（真机：全景模式下仍能开抽屉；Tab 切换后事件委托仍有效）— 真机验收通过
- [x] A5 selfcheck 56→74 项全过；`node --check` exit=0；CRLF 无孤立 LF（自测通过）
- [x] A6 六张 CSV/CONTRACT 零改动（git diff 空）；零外链（grep=0）；抽屉只读 DATA（自测通过）
- [x] A7 MASTER_PLAN / USER_GUIDE / 项目地图同步；数据地图无需新增（抽屉无新数据实体）（自测通过）

## 变更记录

- 2026-11-21 创建；承接 B 档，用户"继续开发"确认。
- 2026-11-21 范围诚实修正：chain/macro 无 code/name 公司主体，抽屉只覆盖四个公司板块。
- 2026-11-21 真机发现：同一 code 跨板块存在（如 688825 同时在 market/compare）时按板块顺序先命中 market，导致 compare 抽屉缺行情段。修正为 `dwFind(code, prefer)` 优先当前板块，复验通过。
- 2026-11-21 完成：74 项自检全过 + 真机全验；数据层零改动。
