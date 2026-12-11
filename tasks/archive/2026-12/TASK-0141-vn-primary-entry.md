# TASK-0141 剧情模式提升为第一卖点主入口

- **状态**：已完成（双副本一致 + 发布 verified + 线上特征串全命中 + 真机 UI 入口验收通过）
- **优先级**：高
- **项目**：tools/french-learner
- **创建日期**：2026-12-11
- **完成日期**：2026-12-11

## 原始需求

用户 2026-12-11 反馈：剧情模式作为最主要卖点，但现在藏得很深——桌面端第 12 个 tab、移动端藏在「更多」抽屉最后一个。要求提到主入口。

## 需求分析

- **目标**：桌面端剧情 tab 提到首位区并高亮；移动端剧情提到底栏主导航第一位；首屏加"进入剧情模式"引导入口。
- **改动点**：
  - `deploy_workbuddy/frontend/index.html`：桌面 view-tabs 顺序 + 移动 m-nav/m-drawer + 首屏引导按钮
  - `deploy_workbuddy/frontend/styles.css`：剧情 tab 高亮样式
  - 双副本同步到外层、sw v20→v21 / main.js?v=15→16
- **不改**：vn.js 状态机/判定逻辑一律不动。

## 方案（已确认）

- **实现思路**：只调整 DOM 顺序与样式，保留所有 id/onclick/data-view 与 switchView/mGo 逻辑。
- **风险与限制**：真被 serve 的是 frontend/ 目录，必须双副本同步；改 JS/HTML 必升缓存版本。
- **用户确认日期**：2026-12-11

## 子任务

- [x] 1. fe-entry-dev 改桌面/移动导航顺序 + 首屏引导 + 样式（vn-tab-featured / vn-nav-featured / vn-entry-banner）
- [x] 2. 双副本 md5 校验（4 文件全一致）+ sw v20→v21 / main.js?v=15→16 + health 装配契约单测 19/19
- [x] 3. 发布 verified=true + 线上 4 文件特征串全命中 + 真机 UI 入口验收通过
- [x] 4. 归档 + Git

## 验收标准

- [x] 桌面首屏可见剧情 tab 且在首位区、高亮（真机：desktopTabs[0]=tabVn featured=true）
- [x] 移动端底栏第一位是剧情，抽屉无重复项（真机：mobileNav[0]=vn featured=true）
- [x] 各入口切换正常，视图渲染无回归（真机：点 tabVn → activeTab=tabVn、viewVn 可见、viewToday 隐藏、剧情内容正常）

## 收口记录（2026-12-11 17:2x）

- 发布用完整参数组合（language=python / installCmd=pip install -r requirements.txt / startCmd=python serve.py / port=8000 / appName=呀呀法语 / domainPrefix=yaya-french / userAskedToPublish=true），verified=true，链接不变。
- 线上核验方式：Node 裸 fetch 被分享网关拦（老坑），改用 agent-browser 持久会话页内 fetch；4 文件（main.js?v=16 / sw.js / index.html / styles.css?v=44）特征串全命中。
- 真机 DOM 验收：桌面 tab 第 1 位 featured、移动底栏第 1 位 featured、banner 可见、tabVn 切换后 viewVn 真实渲染（面板 id 是 viewVn 驼峰，非 view-vn）。
- 已知非阻塞：发布返回 applicationSyncWarning（控制面记录态滞后），链接可用；按既往经验属记录态问题，不影响服务。
