# TASK-0056 任务迁移诚实降级：云端覆盖检测与明确提示

- **项目**：workbuddy-multi-account
- **创建日期**：2026-11-20
- **完成日期**：2026-11-20
- **状态**：已完成（自测通过；真机切号未做，避免中断用户客户端会话）
- **方案来源**：用户 2026-11-20 确认选择「诚实降级（推荐）」

## 原始需求

用户：本地电脑任务迁移不见了（客户端侧边栏任务变少/空了）。

## 需求分析与根因

- 13:26 的迁移确实把 9 个任务写进 my-work 快照，条目字段合规、数量正确。
- 反编译 `G:\WorkBuddy\resources\app.asar` 确认：本地 `sidebar-list-snapshot.json` 只是 seed（`wb:sidebar:seed` 事件，标记 `stale: true`），侧边栏权威列表来自云端 `GET /v2/as/conversations/`，`ListChange` 覆盖 seed；bundle 内有 `logCacheAuthoritativeOverwrote(...)`。
- 客户端 `updateConversation` 仅支持 title/visibility/status/extraInfo/expertId/locale，**没有改会话归属的接口**。因此本地写快照与 `sessions.user_id` 无法让迁移结果在客户端侧边栏持久可见。
- 结论：不做云端伪造/重建（不可逆、可能重复），改为诚实降级——保留本地迁移，切号后检测覆盖并明确提示。

## 已确认方案

1. 迁移时记录本次搬运的任务 id 列表，随 activate 响应返回。
2. 新增只读校验端点 `POST /api/accounts/{id}/verify-snapshot`，对比目标快照里这些 id 是否仍在。
3. 前端在切号成功后延迟校验；若发现条目丢失，明确提示「客户端已从云端恢复，本次迁移仅本地生效（X/Y 条未保留）」。
4. README 写清限制与原因；补单测覆盖校验函数。

## 改动点

- `services/task_snapshot_service.py`：migrate_tasks 返回 task_ids；新增 verify_snapshot_ids()
- `api/accounts.py`：透传 task_ids；新增 verify-snapshot 端点
- `static/index.html`：切号后延迟校验与提示
- `tests/test_task_snapshot.py`：新增校验用例
- `README.md`：已知限制段落
- 地图/经验库/工作日志/看板

## 验收结果

- [x] 单测 **31/31 通过**（新增 3 例：全部保留/检出覆盖/task_ids 返回），`py_compile` 通过
- [x] 校验端点只读：真实账号 id 全部保留 → `covered=false`；假 id → `covered=true, missing=1`；未知账号 404；调用前后快照 sha256 一致
- [x] 面板含新提示文案；切号确认框已写明"迁移仅本地快照"
- [x] README v1.6.1 写明 seed→云端覆盖机制与接口能力边界
- [ ] 真机切号后观察提示（未做：会强杀并切换用户的真实客户端会话；端点与页面逻辑已分别验证）

## 遗留

- 云端会话归属不可通过客户端接口修改，跨账号"侧边栏可见"无法实现；本任务按用户裁决做诚实降级，不再承诺持久化。
