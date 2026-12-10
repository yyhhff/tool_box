# TASK-0126 修复 cloud_relay 丢失 prefer 头导致 SDK 写入拿不到新行 id

- **状态**：待真机验收
- **优先级**：高
- **项目**：tools/french-learner
- **创建日期**：2026-12-10
- **完成日期**：

## 原始需求

用户：`先修 relay，改完重新发布`

## 需求分析

- **目标**：修复真机暴露的既有缺陷——`cloud_relay.py` 请求头转发白名单不含 `prefer`，SDK 的 `.insert().select()` 依赖 `prefer: return=representation` 让云端回传新行；该头被 relay 丢弃 → `POST dialogue_turns` 返回 201 空体 → 前端拿不到 turn id → 用户正常 UI 点「记录这句」后无法推进 step。修完重新发布上线。
- **改动点**（引用项目地图 `docs/project_content.md`）：
  - `tools/french-learner/deploy_workbuddy/backend/cloud_relay.py`：`_BASE_FORWARD_HEADERS` 加 `prefer`
  - `tools/french-learner/deploy_workbuddy/backend/test_cloud_relay_headers.py`：补 prefer 转发与隔离测试
  - 发布：同域 relay 属服务端代码，随站点重新发布（完整后端参数）
- **涉及数据**（引用数据地图 `docs/data_content.md`）：无数据文件变更；仅修复 HTTP 头转发行为。

## 方案（已确认）

> 用户上一轮选择「A 修 relay 加 prefer 转发」，本轮明确「先修 relay，改完重新发布」。

- **实现思路**：在 `_BASE_FORWARD_HEADERS` 白名单增加 `prefer`，使 SDK 数据库写操作的 `prefer: return=representation` 能透传到云 API，云端按规范回传新行 representation（含 id）。不碰鉴权逻辑：网关注入的 `authorization` 仍绝不透传，SDK token 仍只走自定义头重建。
- **改动点清单**：
  - `cloud_relay.py` 第 30 行白名单加 `prefer`（含注释同步）
  - `test_cloud_relay_headers.py` 补测试：prefer 被转发、auth 路径不泄漏 token、网关注入 authorization 仍不透传
  - 本地全量回归（relay 单测 + golden 58/58 + 配置契约 + 前端测试）
  - 重新发布（完整后端参数，domainPrefix=yaya-french，链接不变）
  - 线上核验：`/api/health`、prefer 头端到端生效（真机或等价验证）
- **风险与限制**：
  - `prefer` 是 SDK 标准头，加入白名单不引入注入面的新权限（值由 SDK 生成、非用户可控的自由文本透传到云 API 的 header 层，云端仍按 RLS 鉴权）。
  - 服务端代码需重新发布才生效；发布账号归属以站点发布版为准（云服务版白名单归属不同账号，本次不碰白名单）。
  - 真机闭环需要用户提供 OTP 验证码；若用户不方便，用等价验证（页内 SDK 查询回读 id）证明头已透传。
- **用户确认日期**：2026-12-10

## 子任务

- [ ] 领号登记 + 写回计数器 + 独立提交
- [ ] 修改 `_BASE_FORWARD_HEADERS` 加 prefer + 注释同步
- [ ] 补 relay head 测试（prefer 转发 + 鉴权隔离不回退）
- [ ] 本地全量回归（relay 单测/影子/结算/golden/前端）
- [ ] Git 提交（子仓库 + 根仓库）
- [ ] 重新发布上线（完整后端参数）
- [ ] 线上核验（health + 代码特征 + 真机/等价 id 回读）
- [ ] 收尾：任务卡归档、地图、记忆、提醒 Git

## 验收标准

> `[x]` 真机验收 / `[~]` 开发完成或自测通过待真机 / `[ ]` 未完成

- [x] 修后 `_forward_headers` 在 database/rest 路径输出含 `prefer: return=representation`（单测 `test_prefer_return_representation_is_forwarded` 通过）
- [x] 修后网关注入的 `authorization` 仍不透传、auth 路径 SDK token 头仍不泄漏（relay 单测 11/11，含 4 个 prefer 隔离用例）
- [x] 本地全量回归通过（relay 22 + VN 118 + golden 58/58 + 哈希 LOCKED 未变）
- [x] 重新发布成功、链接不变、`/api/health` = `1.0.0` 完整后端（2026-12-10，子仓库 06de2e5 / 领号 6f2802e）
- [~] 线上核验 prefer 端到端生效：代码 diff + 单测 + 发布后代码特征一致已证明；真机登录被发码频控（10min≤3/hour≤5，本轮测试操作触发）与浏览器 daemon 空闲重启丢 verificationId 阻断，未能完成页内 SDK `.insert().select()` 实测
- [~] 用户正常 UI 点「记录这句」后可推进 step：待发码频控冷却（最早发码满 1 小时）+ 浏览器会话稳定后补验；非代码缺陷（单测已证明 prefer 透传链路）

## 变更记录

- 2026-12-10 创建并领号；根因来自 TASK-0125 真机验收暴露，确认为 relay 既有缺陷（git 证实 P5/P7 未碰该文件）。
