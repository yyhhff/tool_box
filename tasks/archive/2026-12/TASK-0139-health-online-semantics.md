# TASK-0139 真机二次修正：在线语义收敛（setOnline 不依赖 /api/* 数据）

- **状态**：已完成（开发+自测+真机验收通过）
- **优先级**：高
- **项目**：tools/french-learner
- **创建日期**：2026-12-11
- **完成日期**：2026-12-11

## 原始需求

TASK-0137 首次真机验收暴露：页面 health 恢复正常后仍永久卡 `online:false`。根因是 setOnline 以"重拉 /api/scenes+cards+profile 成功"为前提，而云服务版本地后端这些端点是空壳。本任务做根因收敛。

## 需求分析

- **目标**：在线语义 = health 探测 OK + 云登录闸门通过，与本地业务 API 是否有数据无关；业务数据端点失败只降级内容，不拖垮在线态。
- **改动点**（引用项目地图 `docs/project_content.md`）：
  - `frontend/js/views/reading.js`：新增 `mergeOnlineData` 纯函数；setOnline 改为直接回在线、可选 `better` 载荷
  - `frontend/js/main.js`：去掉 goOffline 调用、业务失败只降级数据；云闸门失败作为离线合法触发
  - `frontend/js/views/chat.js` / `review.js`：4 处业务端点失败去掉 setOffline，走本地 fallback
  - 双副本同步、sw v19→v20 / main.js?v=14→15、entry.contract + health 单测
- **涉及数据**：无数据文件变更。

## 方案（已确认）

> 用户 2026-12-11 授权"发布+真机验收"，真机发现缺陷后的同类根因修正属授权闭环。

- **实现思路**：在线态只由可信信号（health watch 连续失败 + 云闸门失败）驱动；业务数据端点（/api/*）缺失一律用 fallback 降级，不切在线态。
- **风险与限制**：chat/review 业务失败不再切离线，极端情况下用户可能看到 fallback 内容而非报错——符合"离线演示"设计，可接受。
- **用户确认日期**：2026-12-11

## 子任务

- [x] 1. reading.js 新增 mergeOnlineData 纯函数 + setOnline 直接回在线（可选 better 载荷，不拉 /api/*）
- [x] 2. main.js init 业务数据失败只降级不 goOffline；云闸门失败保留 setOffline
- [x] 3. chat.js/review.js 4 处业务端点失败去 setOffline，走本地 fallback
- [x] 4. 双副本同步（main/reading/chat/review md5 一致）+ sw v20 / main.js?v=15 + health 单测加 2 条真机回归契约
- [x] 5. 二次发布 + 真机复验：离线态下 health 恢复能自动回在线、badge 消失

## 验收标准

- [x] health 单测 19/19（含新增 2 条真机回归契约：setOnline 不因 /api/* 空拒绝回在线、main.js 无 goOffline 调用）；全量 225 项 223 通过（2 条 vn_semantic 陈旧断言既有基线）
- [x] 真机（v20/?v=15 二次发布后）：页面加载新代码 online=true/badge hidden/scenes=4；setOffline→online=false/badge 显示；setOnline()→true/online=true/badge hidden/数据保留。**注意**：首次 reload 因 SW cache-first 仍 serving 旧 reading.js，需新 SW 激活后再 reload 一次才生效（已验证）

## 变更记录

- 2026-12-11 创建，领号 0139（fe-health-dev 真机二次修正，主理人收口）
