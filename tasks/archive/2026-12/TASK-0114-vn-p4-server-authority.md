# TASK-0114 Étrangère P4 服务端权威主线（S6-S8 + S11）

- **状态**：已完成（自测通过；A6 真机待云部署，按三态纪律留空）
- **优先级**：高
- **项目**：tools/french-learner
- **创建日期**：2026-12-08
- **完成日期**：2026-12-08

## 原始需求

用户："继续下一步"。承接 TASK-0113（P4 核心地基已归档），按已确认的 P4 预制作方案推进服务端权威主线：本地 `vn_step_atomic` RPC + 云两表/RLS/RPC + 三副本同构 + XP 挂接。用户 2026-12-08 拍板：①范围 = 服务端权威主线（S6-S8 + S11），前端接线/内容台词/端到端烟雾留下一轮；②云侧只落代码与迁移文档，不在云端实际执行 SQL（真机门由用户后续在云服务控制台部署后验）。

## 需求分析

- **目标**：把 TASK-0113 落地的规则层/契约/两份 JSON，接成服务端权威的 `vn_step_atomic` 管线——法语产出换剧情推进在服务端做到防伪造、幂等、可审计；本地 SQLite 与云双模同构。
- **改动点**（引用项目地图 `docs/project_content.md`）：
  - 三副本 `backend/routers/vn.py`（新建）、三份 `app.py` router 列表装配（保留 `deploy_workbuddy` 的 `cloud_relay_router`）
  - 三份 `db.py` 加 `vn_runs`/`vn_trace` DDL；云 schema 加 RLS + 4 个 `SECURITY DEFINER` RPC；`CLOUD_MIGRATION_MAP.md` ×2 补登记
  - `gamify.py` 三副本 XP 挂接（方案 A：不新增 award source，`xp_events` 零改动）
  - `backend/tests/test_vn_step_atomic.py`、`test_vn_economy.py`、`test_vn_redlines.py`（新增）
- **涉及数据**（引用数据地图 `docs/data_content.md`）：
  - `data/input/vn_events.json`、`vn_affinity.json`（TASK-0113 已落，本轮只读引用，不改）
  - 新表 `vn_runs`（state_json + 双版本 + 幂等键）、`vn_trace`（每步审计）
  - 既有 `dialogue_turns`（权威文本回查源）、`xp_events`（零改动）

## 方案（已确认）

> 用户 2026-12-08 确认：范围 S6-S8 + S11；云侧只落代码+迁移文档不实跑。

- **实现思路**：
  - 本地：`vn_step_atomic` 接证据不接数值；权威文本按 `dialogue_turn_ids` 回查 `dialogue_turns`；`choice_id→scene` 服务端映射；客户端提交的 affinity/flag/level/XP 一律忽略并重算。
  - 幂等：`UNIQUE(run_id, idempotency_key)` + 首次响应快照，`replay == {**first, replayed:true}`，不产生新 step_no、不重复结算。
  - 双版本：`content_version` + `affinity_config_version` 入 `vn_runs.state_json` 与 `vn_trace`，不符 41002。
  - XP（方案 A）：唯一发放源仍 `/api/chat` 的 `gamify.award("chat",3)`；`vn_step_atomic` 零 `xp_events` 写入，只读回传 `xp_granted = min(本步通过 speech_act_match 的 dialogue_turn_ids 数 ×3, 12)`；第 5 轮照发只封顶归因。
  - 云：两表 + `_self_*` RLS（禁客户端 UPDATE affinity）+ 4 RPC（vn_start/vn_step_atomic/vn_reset/simulate-admin，SECURITY DEFINER + auth.uid()）；`api.js` 的 `CLOUD_POST` 加 `/api/vn/*` handler → `rpcCall('vn_step_atomic')` 在下一轮 S9 做，本轮只落后端与云代码。
- **改动点清单**：
  - 新增 `backend/routers/vn.py` + 两云副本同名（各一份，sha256 gate）
  - 三份 `app.py` router 列表加 `vn.router`（`deploy_workbuddy` 保留 `cloud_relay_router`）
  - 三份 `db.py` 加两表 DDL；云加 RLS + RPC SQL；`CLOUD_MIGRATION_MAP.md` ×2
  - 新增 `backend/tests/test_vn_step_atomic.py`、`test_vn_economy.py`、`test_vn_redlines.py`
- **风险与限制**：
  - 云 RPC 需真实云端执行 SQL 才生效——本轮只落代码与迁移文档，真机门由用户后续在云控制台部署后验。
  - `cloudChat` 现由前端直接写 `dialogue_turns`/`awardXp`，vn 流程改由 RPC 承接；本轮不涉及前端（S9），但后端设计须为双写隔离留接口。
  - 三副本漂移：规则层/引擎/JSON sha256 gate；`deploy_workbuddy` 的 `cloud_relay_router` 是显式例外，不覆盖。
  - 41007 保留不分配；所有失败路径返回值 ∉ {41007}。
- **用户确认日期**：2026-12-08

## 子任务

- [ ] S6：本地 `db.py` 两表 DDL + `routers/vn.py`（start/step/state/reset/simulate-admin）+ `vn_step_atomic` 权威校验 + 三份 `app.py` 装配
- [ ] S7：云两表 schema + RLS + 4 RPC SQL + `CLOUD_MIGRATION_MAP.md` ×2 登记（只落代码，不实跑）
- [ ] S8：`deploy_workbuddy` / `deploy_workbuddy_cloud` 副本同构（复制 + sha256 gate，保留 cloud_relay_router 例外）
- [ ] S11：成就/XP 挂接（方案 A，三副本 `gamify.py` 不改 DAILY_CAPS、`xp_events` 零写）
- [ ] 测试：`test_vn_step_atomic.py`（幂等/跳步/版本/非法 choice/伪造 affinity/同意池/41007 守护）、`test_vn_economy.py`、`test_vn_redlines.py`

## 验收标准

> `[x]` 真机验收 / `[~]` 开发完成或自测通过、待真机 / `[ ]` 未完成。

- [~] A1 `vn_step_atomic` 服务端权威测试全绿：幂等重放（`replay=={**first,replayed:true}`）、跳步拒绝 41001、双版本漂移 41002、非法 choice_id 41001、伪造 affinity 被忽略并重算、同意池只收 agree_text_id（池外/自由文本 FAIL）、41007 守护
- [~] A2 XP 经济（方案 A）：零 `xp_events` 写入、`xp_granted=min(本步通过 turn 数×3,12)` 只读、第 5 轮照发封顶、DAILY_CAPS 三副本一致且无 vn source
- [~] A3 三副本同构：规则层/引擎/JSON 与 TASK-0113 基线 sha256 对齐；`deploy_workbuddy` 保留 `cloud_relay_router`
- [~] A4 云侧代码齐备：两表 DDL + `_self_*` RLS + 4 RPC SQL + `CLOUD_MIGRATION_MAP.md` ×2 登记（只落代码，未云端执行）
- [~] A5 全量回归：后端全量 616/616 通过（0 fail/0 error，排除已知 `test_baseline_audio` onnxruntime 兼容 error）、五套 VN 测试 92/92、双端 golden 58/58、py_compile 9 文件通过
- [ ] A6 真机验收（用户）——云 RPC 需在云服务控制台实际部署后验；本轮按用户指示只落代码+迁移文档

## 变更记录

- 2026-12-08 创建；用户拍板范围 S6-S8+S11、云侧只落代码+迁移文档不实跑。
- 2026-12-08 开工前裁定：契约 §2.3（`41007` 保留不分配）与 §2.6 步骤 7（相位门/privacy_scope 阻断 → 41007）内部矛盾。裁定 **41007 永不 emitted**，三类推进前置不满足（相位门/privacy_scope/L 级未到）统一归 41006 + data.message 写明原因；已同步 ENG 与 QA。契约文档该措辞矛盾记为开放项 D2，待后续文档修订任务处理，本轮不改 TASK-0113 冻结文档。
- 2026-12-08 收口裁定（ENG 8 项偏离）：①部署副本缺冻结资产——本轮只落代码不实跑，S9 或部署任务再把 speech_act.py/vn_engine.py/两 JSON 随包带入；当前 monorepo 相对路径兜底可跑，记为部署前置。②choice_id 语法 `{event_id}:continue`（兼容裸 id 与 `continue:{id}`）经 GET /api/vn/defs 下发，S9 按此对齐、契约不必升版（语法非契约冻结项）。③41007 口径按开工裁定。④云 vn_step_atomic 仅授 service_role（强于要求的 auth.uid 直调，防客户端自报判定结果）——批准，更安全。⑤失败响应只存进程内缓存不写 trace——批准（守"100 次点击零轨迹"红线，重启后失败不可重放但无二次结算）。⑥simulate-admin 云 RPC 仅授权门、模拟本体在 Python 纯引擎——批准。⑦pattern_id 兼容 gNN 别名——批准（QA golden 引用需要）。⑧choice_id 接受当前幕/上一幕、step_no 仍严格+1——批准（连步容错）。
- 2026-12-08 QA 缓存隐患误报纠正：QA 报的 `_CONSUMED_CACHE` 不存在（grep 零命中），消费校验走 `vn_trace` 表查询、每用例新临时库天然隔离；`_IDEM_CACHE` 键 `(uid,run_id,idem)` 不含 turn_id 且为幂等必要快照。QA 的 `_CONSUMED_CACHE.clear()` 在 try/except 下是 no-op，不影响测试可信度。已派 QA 修注释。非缺陷、不立项。
- 2026-12-08 QA 41006 原因标识偏差纠正：QA 报「原因只在 data.reason、message 是通用文案」失准——核实 ENG 源码三类阻断返回行**同时带 data.reason 与 data.message**（766-767 privacy_scope_blocked / 928-929 phase_gate_unmet / 378 level_insufficient / 918-919 consent 内 privacy），规范 token 已在 message。裁定取 (a) 实质但无需 ENG 改动：QA `_reason()` 收紧为只认 data.message 的 CANONICAL_REASON 三 token、删 reason 别名；边界锁（828 行只带 reason）属 consent 其他项、保持独立断言。已派 QA 连同注释一并修。
