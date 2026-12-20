# TASK-0162 为你精选卡片悬停详情浮层（含官网跳转链接）

- **状态**：已完成（产品完工、真机验收 8 项全过；台账归档收口）
- **优先级**：中
- **项目**：ai-event-dashboard（独立工作区 `D:/WorkBuddy/2026-12-13-23-21-42`，独立 Git 仓库）
- **创建日期**：2026-12-20
- **完成日期**：2026-12-20

## 原始需求

用户：「为你精选这里的赛事也可以像下面的赛事卡片一样跳转链接，或者鼠标移到上面，展示类似下面的详情卡片，里面有跳转链接」。经确认，用户选择「悬停弹出详情浮层」方案（非卡片直接加链接、非两者都要）。

## 需求分析

- **目标**：精选卡（3 张 .tp）从纯展示升级为可悬停弹出详情浮层，浮层内含赛事官网跳转链接，让精选区也能直达报名。
- **改动点**（引用项目地图 `docs/project_content.md`）：ai-event-dashboard 看板 HTML 精选区 renderTop + 新增浮层。
- **涉及数据**（引用数据地图 `docs/data_content.md`）：无新数据；复用 DATA/DETAIL/SCORE 中 x.link/x.cost/x.res/x.req/x.tip 等既有内联字段。

## 方案（已确认）

- **实现思路**：新增独立浮层（挂 body、fixed 定位、pointer-events:auto，区别于现有不可点击的 tipPanel），hovercard 显示/隐藏（含鼠标从卡片移到浮层不消失的安全区），键盘 focus + 触屏点击兼容，纳入 closeAllOverlays 互斥。
- **改动点清单**：
  - renderTop 的 .tp 卡片加 data 标识与 tabindex/role，绑定 hover/focus/click。
  - 新增浮层 DOM + CSS（浅色卡片、箭头、详情三行、底部跳转链接）。
  - 新增浮层 JS 控制（显示定位、延时隐藏、安全区、Esc、触屏、窄屏 clamp）。
- **风险与限制**：hovercard 安全区（卡片↔浮层移动不闪断）是核心难点；与现有 tooltip/listbox 浮层互斥需验证；不得引入 select/emoji。
- **用户确认日期**：2026-12-20

## 子任务

- [x] Phase 1 视觉规范（visual-designer）：独立浅色浮层 #tpHover、同色三角箭头、金卡顶部线强调、复用 .drow/.foot a、hover 触发态、窄屏 clamp
- [x] Phase 2 体验规范（ux-designer）：hcState 单例+120/160ms 延时、document 委托安全区、定位翻转/clamp、键盘/触屏、keepHover 互斥、render 重建关闭
- [x] Phase 3 前端落地（frontend-engineer）：#tpHover 独立浮层+箭头+触发态、hcState 单例状态机、document 委托安全区、定位翻转/clamp、键盘/触屏、keepHover 互斥、render 重建关闭；三处取舍（滚动容器下沉 .hc-scroll / scroll 过滤浮层内滚动 / hcRestoringFocus 一次性屏蔽回焦）
- [ ] 主理人汇编 + 浏览器真机验收 + git 提交
- [ ] 任务卡归档 + 状态表 + 两地图 + 推送

## 验收标准

- [x] 悬停精选卡弹出详情浮层，含名称/奖金/截止/精选理由/成本/资源/要求 3 行/官网跳转链接（真机：gold 卡 PetFinder hover 完整渲染）
- [x] 浮层链接可点击、href=x.link 与官方一致、target=_blank rel=noopener noreferrer（真机核对）
- [x] 鼠标从卡片移到浮层不消失（hideTimer 取消）、移出 160ms 隐藏；120ms 延时防误触（真机通过）
- [x] 键盘 focus 即显示、Esc 关闭且焦点回原卡、显示态链接可聚焦；触屏点击开/再点关（真机模拟 hover:none 通过）
- [x] 浮层互斥（closeAllOverlays 关闭）、定位下方充足不翻转/空间不足上翻/窄屏 375px clamp 不溢出（真机通过）
- [x] 真机验收全流程通过；node --check 语法 OK（129604 JS 字符）；render 重建时浮层关闭无残留
- [~] git 提交（独立仓库）+ tool_box 台账归档推送（收口中）

## 变更记录

- 2026-12-20 创建
- 2026-12-20 完成：UI 专家团三阶段（视觉→体验→前端）+ 主理人真机验收 8 项全过；独立浮层 #tpHover 承载可点击链接，安全区/定位/键盘/触屏/互斥/重建均通过
