# TASK-0125 Étrangère VN P7：语义判定正式接入（B 方案·服务端权威微调）

- **状态**：代码就绪 / 自测通过（未上云、未发布、未真机；切 enforce 待用户拍板）
- **优先级**：高
- **项目**：tools/french-learner
- **创建日期**：2026-12-09
- **完成日期**：

## 原始需求

- 用户选①「正式接入语义判定」；经两轮方案确认，拍板 **B 服务端权威调好感** + 脏话「按角色/情境取负或中性」口径。
- 「就按影子模式的结论接进主线，用服务端权威的方式；脏话按人物反应处理；接受 relay 代调 + ±1 微调的作弊边界，按你给的缓解设计做。」

## 需求分析

- **目标**：把 TASK-0124 影子模式验证通过的 WorkBuddy LLM 语义判定（A 硬边界召回 100%、B 方向一致 91.67%、verdict=可评估接入）接入线上剧情结算，让「用户意图 + 角色主体感受」驱动好感微调与硬边界拒绝；守住法语唯一钥匙、服务端权威、防伪造三条红线。
- **技术死结与唯一解法**：云端只有 SQL RPC + Auth/DB/Storage/LLM 四模块，无云函数/Edge Function → SQL 无法自产判定；LLM 只前端 SDK 可调用 → 判定默认在不可信客户端。唯一服务端权威路径 = **relay 代调 LLM + 注入入参**（relay 转发时持用户 token，可用同一 token 调云端 LLM）。
- **作弊边界（用户知情接受）**：恶意用户可绕过 relay 直调云端 RPC 伪造判定。缓解：语义判定只做 ±1/±2 好感微调，不碰 `speech_act.passed`、不决定 L 级门槛（升级仍靠法语证据 + 阈值）；`redline_flag=true` 强制拒绝该步。伪造收益 ≤ ±1 且法语证据仍必过。
- **改动点**（引用 `docs/project_content.md`）：
  - `tools/french-learner/deploy_workbuddy/backend/cloud_relay.py`：vn 请求语义中间件（代调 LLM + 注入 + 降级）
  - `tools/french-learner/docs/VN_SQL_RULES_MIGRATION.md`：SQL 结算层语义入参 + 灰度三态（新 DDL 需上云）
  - `tools/french-learner/deploy_workbuddy/frontend/js/api.js`：`semantic_verdict` 入参接线（删前端判定权）
  - `tools/french-learner/data/input/vn_semantic_eval.json`：4 条 profanity 口径修订
  - 三副本同源同步 + SW 升版 + 两张地图登记
- **涉及数据**（引用 `docs/data_content.md`）：
  - `vn_semantic_eval.json`（入 git，口径修订）
  - `vn_trace`（语义判定观测字段，云表）
  - `vn_runs.state_json.affinity`（服务端权威微调目标）

## 方案（已确认，架构已修正）

- **架构修正（2026-12-09）**：原 B 方案「relay 代调 LLM + 手拼 `/.cloud/llm/*`」撞云服务 LLM 文档 Forbidden Patterns（第 535/537 行：禁 server proxy / 手拼 LLM 路径），违规不可上线。经用户二次确认，改为**合规变体**：前端 SDK `llmText()` 合规调 LLM 得 `semantic_verdict` → 随 RPC 入参提交 → 服务端 SQL 格式校验 + 灰度三态 + ±1 微调 + redline 拒绝。结算权在服务端，判定来源在前端（可伪造但收益 ≤ ±1，法语证据仍必过，用户知情接受）。
- **实现思路**：
  - 前端 `views/vn.js`：step 前用 SDK `llmText()`（SYSTEM_PROMPT 从契约同步）对 `lastUserText + character(event_id 映射) + event_id` 得 5 键判定，超时/失败/降级置 null 不阻塞；`api.js` 的 `vnStepBody` 白名单加 `semantic_verdict` 并传 `p_semantic_verdict`。
  - 云端 `vn_step_atomic` 增 `p_semantic_verdict` 入参，`vn_settlement` 校验（evidence 为权威 `v_fr` 子串、intent/feel 枚举、confidence 范围）+ 灰度三态（off/shadow/enforce，默认 shadow）+ ±1 微调 + redline 拒绝；`speech_act_match` 主体与 `dialogue_turns` 权威文本链路 LOCKED 不动。
  - character_id 由 `event_id` 经 `vn_frozen_slots` 权威映射推出（前端 evDef.character + SQL `vn_frozen_slots`），不需新增前端状态。
- **改动点清单**：
  1. ✅ 脏话口径修订 + 重跑对拍（49 条，B 91.67%→100%，已提交 9e5678a）
  2. 前端 SDK 语义判定 + 入参接线 + 测试
  3. SQL 结算层扩展 + 灰度三态 + golden 58 零回退 + 语义新增例（设计文档 + 上云 SQL 脚本，实际执行需用户授权）
  4. SW 升版 + 三副本同步 + 地图登记
  5. 全回归 + 真机 + 灰度门控（默认 shadow，切 enforce 须用户拍板）
- **风险与限制**：
  - SQL 函数签名变更需重新上云执行 DDL — **实际执行须用户确认云服务账号/授权**，本期只产出脚本与本地 golden，不擅自上云
  - 判定来源在前端可伪造 → 收益压到 ±1、不碰 passed/L 级门槛、法语证据仍必过（用户知情接受）
  - 前端 LLM 调用每步 +1~3s 且消耗积分；超时/失败置 null 回退 SQL 不阻塞剧情
  - 未真机验收前不得切 enforce、不得归档
- **用户确认日期**：2026-12-09（两轮 AskUserQuestion 选 B + 脏话按角色；第三轮确认 relay 违规后改合规变体）

## 子任务

- [x] 冻结基线 + 领号登记
- [x] 脏话口径修订 + 重跑盲判对拍（49 条 B 91.67%→100%、A100%，提交 9e5678a；架构由 relay 代调改合规变体，契约 4f8ac13）
- [x] 前端 SDK 判定接线 + 测试（2026-12-10 主理人接手：成员 fe-semantic 因 502 网关空流失败、零落盘；新增 `vn_semantic.js` 纯函数模块 + api.js 条件传第 12 参 + 19 例前端测试；判定下沉 api.js shim、vn.js 不改，更小改动面；默认总开关关闭=线上零影响）
- [x] SQL 结算层扩展 + 灰度三态 + golden 回归（2026-12-10：成员 sql-semantic 同因失败零落盘，主理人接手产出 `vn_semantic_sql_patch.sql` 草稿 + `vn_semantic_sql_expected.json` 21 例 + 7 例模拟测试；明确未上云，三处 prompt 一致性锁根治漂移）
- [x] SW 升版 v12→v13 + 新模块预缓存 + 地图登记（仅被 serve 的 frontend/；两历史副本 api.js 未 import 新模块、本期不发布故不动）
- [~] 全回归通过（golden 58/58 + 配置契约 19 + 影子 16 + 结算 7 + 前端 199/199 + 哈希 LOCKED）；真机 + 灰度门控未做（需用户验证码/上云授权/拍板切 enforce），归档待真机后

## 验收标准

- [x] golden 58/58 零回退；`speech_act.py`（d43350ff…）+ `vn_events.json`（a8237427…）哈希 LOCKED 未变
- [x] 脏话口径修订（49 条）：盲判对拍 A=100%、B 91.67%→100%、基准与「按角色/情境」裁定一致
- [x] 前端 SDK 5 键判定：成功/超时/低置信/非法枚举/redline 不一致/evidence 非子串全部降级为 null 不阻断（前端 19 例锁定）；失败回退纯 SQL
- [x] SQL 结算设计：semantic_verdict 只做 ±1 微调 + redline 41010 拒绝；不碰 passed、不碰 L 级门槛；灰度三态默认 shadow（脚本草稿 + 21 golden + 7 模拟测试，未上云）
- [x] 前端不持判定权；SW v13 预缓存就位；默认总开关关闭=线上零影响；三副本数据文件未受影响
- [~] 真机：shadow 模式 start/step/state 闭环 + 语义观测落 trace（未做，需用户开浏览器窗口给验证码）；切 enforce 须用户拍板
- [~] SQL 上云 DDL：2026-12-10 已从 12-08 上云原文精确生成完整可执行 SQL（6 函数/12 参 step/11 参 settle，结构自检+golden58/58+语义7/7）+ 拆 12 条单语句 + 执行手册；**执行被账号归属阻塞**（当前账号非云服务版 wbapp_Axofthq5Vhewj6RD0IncyL owner，18302），待用户切账号。详见 `docs/VN_SEMANTIC_SQL_EXEC_RUNBOOK.md`

## 变更记录

- 2026-12-09 创建：领号 TASK-0125（next_id 125→126，写回提交 b58e0c6），B 方案经两轮用户确认。
- 2026-12-09 架构纠错：relay 代调 LLM 撞云服务 Forbidden Patterns，用户三次确认改合规变体（契约 4f8ac13）；脏话口径根因修复（提示词编码「按角色/情境」+ 补 E049 严谨角色样本 + 三处 prompt 一致性锁），B 91.67%→100%。
- 2026-12-10 成员失败接手：fe-semantic / sql-semantic 因上游网关空流（502 ENETUNREACH，卡 713 分钟）失败且零落盘。主理人直接实施：判定下沉 api.js shim（vn.js 不改）、默认总开关关闭保线上零影响、SQL 脚本草稿明确未上云。全回归全绿。真机/上云/切 enforce 留待用户。
- 实现偏离契约 §3.1/§3.3 的记录：判定从 `views/vn.js` 下沉到 `api.js` 的 `/api/vn/step` shim（llmText 本就在此可用，减少改动面）；character 用 `vn_frozen_slots` 一致映射表而非 evDef.character（更权威）；第 12 参仅判定非 null 时才传（保 11 参云端函数兼容、线上零影响）。合规本质不变：仍前端 SDK 调用 + 服务端 SQL 校验。
- 2026-12-10 用户拍板「先推进 SQL 上云 DDL + 切 enforce，真机列待办」：只读探查发现当前账号非云服务版应用 owner（db 18302 / inspect unknown），SQL 执行与切 enforce 均被账号硬阻塞，按规则不换 ID 绕过、停等用户切账号。切账号后按 `VN_SEMANTIC_SQL_EXEC_RUNBOOK.md` §1-§4 执行（含 enforce 开关与前端 SEMANTIC_V2_ENABLED 同步+重发）。前端开关不提前改——避免传第 12 参给 11 参 RPC 造成线上异常。
