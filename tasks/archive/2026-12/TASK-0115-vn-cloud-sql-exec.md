# TASK-0115 Étrangère VN 云端 SQL 落地 + 存档闭环

- **状态**：已完成（云端 SQL 落地 + 结构核验 + 本地冒烟全绿；2026-12-09 AI 浏览器真机存档闭环 start→step→state 读回通过）
- **优先级**：高
- **项目**：french-learner
- **创建日期**：2026-12-08
- **完成日期**：2026-12-09

## 原始需求

> 用户：「接着推进，先把云端 SQL 执行和 VN 存档做出来」→ 选择「切回原账号」路径：切到当时开通云服务的账号，在 `wbapp_Axofthq5Vhewj6RD0IncyL` 执行 VN 建表/RLS/4 个 RPC，沿用现有 24 表和线上代理链路，不改动线上结构。

## 需求分析

- **目标**：把 TASK-0114 已在文档落地的 VN P4 云端 schema（vn_runs / vn_trace 两表 + RLS + 4 RPC）在云数据库真实执行，使服务端权威存档（start/step/state/reset）具备云端持久化能力。
- **改动点**（引用项目地图 `docs/project_content.md`）：
  - `tools/french-learner/deploy_workbuddy_cloud/docs/CLOUD_MIGRATION_MAP.md`（§6.2 签名修正）
  - `tools/french-learner/deploy_workbuddy/docs/CLOUD_MIGRATION_MAP.md`（§6.2 签名修正，同源副本）
  - `tools/french-learner/docs/VN_CLOUD_SQL_EXEC.md`（新增：逐条 SQL 清单 + 执行记录）
- **涉及数据**（引用数据地图 `docs/data_content.md`）：
  - 云数据库 `wbapp_Axofthq5Vhewj6RD0IncyL`：新增 `vn_runs` / `vn_trace` 两表 + 各自 RLS + 4 个 RPC（`vn_start` / `vn_step_atomic` / `vn_reset` / `vn_simulate_admin`）

## 方案（已确认）

> 2026-12-08 用户确认「切回原账号」路径并执行「继续」。

- **实现思路**：账号切回后复用现有 24 表的云应用，逐条 `exec_sql(mode=migrate)` 执行 §6 的建表/RLS/GRANT/RPC；执行前修正 §6.2 与 §6.3 签名不一致；执行后用只读工具核验表/RLS/函数存在；本地 SQLite 三副本代码同源不动。
- **改动点清单**：
  - 修两份 CLOUD_MIGRATION_MAP §6.2 签名（vn_start 首参 bigint、vn_step_atomic 11 参）
  - 云端逐条执行 §6.1 建表+RLS、§6.2 权限、§6.3 四 RPC
  - 新增 `docs/VN_CLOUD_SQL_EXEC.md` 记录清单与执行结果
- **风险与限制**：
  - DDL 为不可逆高影响操作，逐条执行、即时核验，不 DROP 任何已有对象（`CREATE TABLE IF NOT EXISTS` + `CREATE OR REPLACE FUNCTION` + `DROP POLICY IF EXISTS` 均幂等）。
  - `vn_step_atomic` 仅授予 `service_role`，防止客户端自报判定结果；若云数据库无 service_role 角色需实测确认。
  - 云端真机存档闭环（登录用户 start→step→state 读回）需用户配合邮箱收码，本任务做到「SQL 落地 + 结构核验」，真机交互另标。
- **用户确认日期**：2026-12-08

## 子任务

- [x] 领号登记（本文件）+ next_id 115→116
- [x] 只读核查云库现状（24 表在、vn_* 缺；PG 17.11 / gen_random_uuid / auth.uid 齐备）
- [x] 工程成员核对 RPC 调用签名 + 修两份 §6.2 文档 bug
- [x] 逐条执行 §6 云端 SQL（20 条全成功：§6.1 建表/RLS → §6.3 四函数 → §6.2 GRANT）
- [x] 只读核验：表结构 / RLS 策略 / 函数签名与权限（pg_class/pg_policies/proacl）
- [x] 存档闭环冒烟（云端 migrate 角色幂等/跳步 + 本地 SQLite 54 例全绿）
- [x] 更新地图 + 文档 + 任务看板
- [x] 云端登录用户真机存档闭环（2026-12-09 AI 浏览器收码 iayuhg@qq.com 登录 → `vn_start` 200 → `vn_step_atomic` 200 code=0 → `/api/vn/state` 读回一致；跨 owner/同意双闸等条件项见 TASK-0121 标 `[~]`）
- [x] 用户确认后归档 + Git 提醒（2026-12-09 随 VN S9 收口）

## 验收标准

> `[x]` 真机验收通过 / `[~]` 开发完成或自测通过、待真机 / `[ ]` 未完成

- [~] 云数据库存在 `vn_runs` / `vn_trace` 两表，字段与 §6.1 一致（实测 26 表，字段/默认值/双 UNIQUE 对齐）
- [~] 两表 RLS 已开启且仅有本人 SELECT 策略（relrowsecurity=true，各一条 self_select）
- [~] 4 个 RPC 以正确签名创建，权限符合 §6.2（vn_step_atomic 仅 service_role；proacl 实测确认）
- [~] 本地 SQLite 权威 step 冒烟通过（22 + 32 = 54 例全绿；云端幂等/跳步冒烟通过）
- [x] 云端登录用户真机存档闭环（start→step→state 读回）—— 2026-12-09 AI 浏览器会话完成：收码登录 → `vn_start` 200 → `vn_step_atomic` 200 code=0（step_no=1、flags=[bought_bread]、XP 只读 3、affinity anais 0→2）→ 存档读回一致；同幂等键重放 `replayed=true`、`vn_trace` 不增行、`xp_events` 0 行

## 变更记录

- 2026-12-08 创建；用户切回原账号后云库可访问，`wbapp_Axofthq5Vhewj6RD0IncyL` 24 表齐全、VN 两表未建。
- 2026-12-08 执行偏差：① 文档 §6 排版顺序 §6.1→§6.2→§6.3 错误，实际按 §6.1→§6.3→§6.2 执行（GRANT 要求函数先存在）；② 两份 §6.2 签名 bug 由工程成员修复（vn_start uuid→bigint、vn_step_atomic 12→11 参）；③ 表级 GRANT 平台默认已给，无需补；④ `describe_table` 的 RLSOn:false 为元数据缓存，以 pg_class.relrowsecurity=true 为准。详见 `docs/VN_CLOUD_SQL_EXEC.md`。
- 2026-12-09 收口：AI 浏览器会话完成真机存档闭环（收码登录 → start/step/state 读回 → 幂等重放），核心 RPC 与云表读写均通过；随 TASK-0121 VN S9 真机一并归档。跨 owner 隔离、同意双闸等条件项因缺第二邮箱/临界存档标 `[~]`，不冒充真机。
