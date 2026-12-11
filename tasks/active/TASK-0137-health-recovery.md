# TASK-0137 修 health 抖动误切离线且无法恢复

- **状态**：待真机验收（开发完成+自测通过；真机需发布后验证，未发布不勾已完成）
- **优先级**：高
- **项目**：tools/french-learner
- **创建日期**：2026-12-11
- **完成日期**：

## 原始需求

修遗留 bug（今日日志「附带发现（未修）」）：`main.js` 启动 `/api/health` 抖动即 `setOffline()` 且无自动恢复 → 登录态正常却走离线演示、submitUserText 拿不到 turn id。用户 2026-12-11 确认按「可恢复健康检查」方案修复。

## 需求分析

- **目标**：health 单次抖动不再永久锁死离线；网络恢复后自动回在线；云版本地后端短暂不可达不拖垮应用。
- **改动点**（引用项目地图 `docs/project_content.md`）：
  - `tools/french-learner/deploy_workbuddy/frontend/js/main.js`（init 健康探测：102-108 行）
  - `tools/french-learner/deploy_workbuddy/frontend/js/views/reading.js`（setOffline 定义 280-288 行，新增 setOnline）
  - 外层历史镜像 `deploy_workbuddy/js/` 同步
  - `sw.js` 缓存版本 + `index.html` main.js `?v=`
- **涉及数据**（引用数据地图 `docs/data_content.md`）：无数据文件变更；state.online 为浏览器内存态（store.js:109 初值 true）。

## 方案（已确认）

> 用户 2026-12-11 确认「可恢复健康检查（推荐）」。

- **实现思路**：
  1. 启动探测从「一次失败即离线」改为**有界重试**（2-3 次，短间隔），且 pre-check 失败不再立即 setOffline，而是标记 probational。
  2. `reading.js` 新增 `setOnline()`：清离线态、恢复真实数据拉取、隐藏 offlineBadge、重渲染。
  3. 增加**后台恢复探测**：离线后按固定间隔 + `visibilitychange`  revisit 试探 health，成功则 setOnline 自恢复。
  4. 云服务版语义：云端登录闸门已给出可信在线态；本地后端 health 仅作能力探测，不再一票否决。
- **改动点清单**：
  - frontend/js/main.js（重试 + 恢复探测调度）
  - frontend/js/views/reading.js（setOnline 导出）
  - frontend/js/store.js（若需 online 态辅助字段，尽量少动）
  - 双副本同步 + 缓存 v19 / main.js?v=14
  - 新增前端单测（健康状态机纯逻辑）
- **风险与限制**：
  - 恢复探测需避免与云网关 login 态冲突；只在已通过 gate 的会话内探测。
  - 定时器需可清理，避免重复 init 叠加多个探测循环。
- **用户确认日期**：2026-12-11

## 子任务

- [x] 1. 新增 health.js 纯逻辑模块（有界重试 3 次 + 连续失败状态机 + 可清理 watch）
- [x] 2. 改 main.js init 探测逻辑（云闸门后单例探测/暴露 setOnline）+ reading.js setOnline + 恢复调度（20s 轮询 + visibilitychange）
- [x] 3. 补单测 health 17/17 + 全量 223 项 221 通过（2 项 vn_semantic 既有失败，非本次引入）
- [x] 4. 双副本同步（main/health/reading 三对 md5 一致）+ 缓存 v19 / main.js?v=14 + entry.contract 白名单
- [ ] 5. 发布 + 真机验证（抖动不离线 / 恢复后在线）——待用户确认发布

## 验收标准

- [x] 启动 health 单次/少量抖动不立即 setOffline（3 次有界重试 + 连续失败达阈值才离线）
- [x] 离线态下网络恢复后自动 setOnline（20s 轮询 + 回前台即时重试），offlineBadge 恢复；代码层已实现，真机待验
- [x] 云登录态正常时不再被本地 health 抖动拖入离线演示（监控器仅在 gate.ok 后启动）；代码层已实现，真机待验
- [ ] 真机验收：模拟/实际抖动后能恢复在线，submitUserText 不再拿不到 turn id

## 自测证据（2026-12-11）

- health 单测 17/17；frontend 全量 223 项 221 通过（2 条 vn_semantic「总开关默认关闭」陈旧断言，TASK-0125 既有基线，非本次）；外层 175 项 172 通过（3 条 cloud 既有失败）。
- 双副本 md5：main 130af2b3…/health b36412a7…/reading cfe2c25d… 三对一致；sw.js 双副本仅注释差异（归一化 diff=0），功能一致。
- 双 sw CACHE=yaya-cache-v19；双 index.html ?v=14。

## 变更记录

- 2026-12-11 创建，领号 0137
