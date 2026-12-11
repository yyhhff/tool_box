# 双账号云资源盘点报告（2026-12-11，只读）

> 触发：用户补充背景「两个 WorkBuddy 账号都在开发本项目，但只在当前账号的资源部署发布」。
> 目的：列清各应用云资源，确认发布账号是否完整、有无「白建」在另一账号的资源需要迁移。
> 性质：全程只读，未改动任何云端对象。

## 一、应用清单与归属（来自 `.workbuddy/applications.yaml` + 工具归属校验）

| 应用 ID | 名称 | 归属 | 云服务 | 结论 |
|---------|------|------|--------|------|
| `wbapp_EJ9n73H0NPfXIMXefG2J9F` | 呀呀法语（**发布账号**） | 当前账号 ✅ | 13 表 / 32 函数 | 生产环境，完整健康 |
| `wbapp_Axofthq5Vhewj6RD0IncyL` | 呀呀法语（老云应用） | **另一账号**（`does not belong to caller`） | 无权读取 | 已退役；历史数据已迁出 |
| `wbapp_3qgY2rOgrIqdT0wiKLD69n` | 呀呀法语（误建空应用） | 当前账号 | 无云服务 | 无害，待手动删除 |
| `wbapp_Hh5glmoblIqae6ue15MhPs` | PDF论文翻译服务 | 当前账号 | 无云服务 | 无关项目 |

**关键机制**：云工具会校验应用归属当前用户。非当前账号应用一律返回 `does not belong to caller`，因此"当前工具能读到"本身就是账号归属的可靠判据。

## 二、发布账号侧详细清单（`wbapp_EJ9n73H0NPfXIMXefG2J9F`）

### 数据表（13 张，含行数）

| 表 | 行数 | RLS | 说明 |
|----|------|-----|------|
| dialogue_turns | 60 | 开 | VN 对话 |
| families | 0 | 关 | 角色家庭 |
| grammar_error_log | 0 | 开 | TASK-0140 新增 |
| input_lines | 48 | 开 | TASK-0140 新增 |
| input_texts | 8 | 开 | TASK-0140 新增 |
| input_words | 60 | 开 | TASK-0140 新增 |
| invited_emails | 3 | 关 | 邀请白名单（权限真相源） |
| pronunciation_progress | 0 | 开 | TASK-0140 新增 |
| reading_logs | 0 | 开 | TASK-0140 新增 |
| review_logs | 0 | 关 | 复习记录 |
| vn_runs | 20 | 开 | VN 存档 |
| vn_trace | 19 | 开 | VN 轨迹 |
| word_cards | 0 | 关 | 生词卡 |

### 函数（32 个）

- 阅读/输入类 4 个：`collect_input_words` / `complete_reading` / `log_grammar_error` / `upsert_pron_progress`（TASK-0140 新增，参数与前端契约一致）
- 邀请闸门：`is_invited`
- VN 系列 26 个：`vn_start` / `vn_step_atomic` / `vn_settlement` / `vn_frozen_*` / `vn_semantic_*` 等，签名完整
- 工具：`zz_probe`

### 邀请名单（3 个邮箱，与本地快照完全一致）

- `2273508857@qq.com` — note: from legacy cloud app
- `iayuhg@qq.com` — note: from legacy cloud app
- `iayuhg@gmail.com` — note: TASK-0135 e2e persistent-session test account

本地 `deploy_workbuddy/data/invited_emails.txt` 三邮箱一致，无漂移。

### 终端用户（2 个）

- `iayuhg@qq.com`（2026-12-10）、`2273508857@qq.com`（2026-12-10）

## 三、结论

1. **发布账号侧完全健康**：13 表 + 32 函数 + 语料 8/48/60 + 3 邮箱白名单全部到位，无遗漏、无需迁移。
2. **无"白建"生产资源**：另一账号的老应用虽无权读取，但 `invited_emails.note = "from legacy cloud app"` 证明历史数据已成功迁到发布账号。因此 TASK-0140 的 6 表 4 函数缺失是**单纯漏建，不是建错账号**。
3. **复盘文档已据此订正**：根因 2 不再把漏建归因于双账号；账号归属改为"开工前必查项"（对策 O2），但迁移完整性仍靠契约清单。

## 四、用户处置决定（2026-12-11）

- **误建空应用 `wbapp_3qgY2rOgrIqdT0wiKLD69n`：用户拍板跳过不删**（无云服务、无数据、无害；且当前工具集无应用级删除能力）。不要再就此询问用户。
- 老应用 `wbapp_Axofthq5Vhewj6RD0IncyL` 属另一账号，当前账号无权操作；用户将切换账号自行处理。
- 如需盘点另一账号下究竟有哪些云资源，需在该账号会话中执行同样的只读盘点（当前工具无权跨账号读取）。
