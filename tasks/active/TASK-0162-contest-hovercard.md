# TASK-0162 为你精选卡片悬停详情浮层（含官网跳转链接）

- **状态**：进行中
- **优先级**：中
- **项目**：ai-event-dashboard（独立工作区 `D:/WorkBuddy/2026-12-13-23-21-42`，独立 Git 仓库）
- **创建日期**：2026-12-20
- **完成日期**：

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

- [ ] Phase 1 视觉规范（visual-designer）
- [ ] Phase 2 体验规范（ux-designer）
- [ ] Phase 3 前端落地（frontend-engineer）
- [ ] 主理人汇编 + 浏览器真机验收 + git 提交
- [ ] 任务卡归档 + 状态表 + 两地图 + 推送

## 验收标准

- [ ] 悬停精选卡（最佳/次优/推荐）弹出详情浮层，含名称/奖金/截止/精选理由/成本/资源/要求/官网跳转链接
- [ ] 浮层链接可点击、target=_blank 新标签打开对应赛事官网
- [ ] 鼠标从卡片移到浮层不消失、移出后延时隐藏，划过不误触
- [ ] 键盘 focus 可触发、Esc 可关闭、链接可 Tab 到达；触屏点击可开可关
- [ ] 与现有 tooltip/listbox/其他浮层互斥正常，窄屏浮层不溢出视口
- [ ] 浏览器真机验收全流程通过；JS 语法检查通过；git 提交（独立仓库）
- [ ] tool_box 台账归档并推送

## 变更记录

- 2026-12-20 创建
