# TASK-0125 Étrangère VN P7：语义判定正式接入（B 方案·服务端权威微调）

- **状态**：进行中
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

## 方案（已确认）

- **实现思路**：relay 拦截 `vn_step_atomic` → 用用户 token 代调云 LLM（temperature=0）得 5 键判定 → 注入 RPC 入参 `semantic_verdict` → 云端 `vn_settlement` 仅映射好感微调 ±1/±2 + redline 拒绝，`speech_act_match` 主体 LOCKED 不动。失败/降级置 null 自动回退纯 SQL。灰度三态 off/shadow/enforce，默认 shadow（只记 trace 不结算）。
- **改动点清单**：
  1. 脏话口径修订 + 重跑对拍（先做，锁定基准）
  2. relay 语义中间件 + 测试（代调/注入/降级/超时/缓存）
  3. SQL 结算层扩展 + 灰度三态 + golden 58 零回退 + 语义新增例
  4. 前端入参接线 + SW 升版 + 三副本同步 + 地图登记
  5. 全回归 + 真机 + 灰度门控
- **风险与限制**：
  - 动 LOCKED SQL 层需重新上云执行 DDL（须用户授权/账号对应）
  - LLM 进主链路每步 +1~3s、消耗积分；relay 超时须回退 SQL 不阻塞剧情
  - 用户可绕过 relay 伪造判定 → 收益压到 ±1（已缓解，用户知情接受）
  - 未真机验收前不得切 enforce、不得归档
- **用户确认日期**：2026-12-09（两轮 AskUserQuestion：B 方案 + 脏话按角色取负/中性；最终确认接受作弊边界）

## 子任务

- [ ] 冻结基线 + 领号登记
- [ ] 脏话口径修订 + 重跑盲判对拍
- [ ] relay 语义中间件 + 测试
- [ ] SQL 结算层扩展 + 灰度三态 + golden 回归
- [ ] 前端接线 + SW 升版 + 三副本同步 + 地图登记
- [ ] 全回归 + 真机 + 灰度门控 + 归档

## 验收标准

- [ ] golden 58/58 零回退；`speech_act.py`（d43350ff…）哈希 LOCKED 未变
- [ ] 脏话 4 条口径修订后，盲判对拍 A=100%、B 一致率不降、基准与裁定一致
- [ ] relay 代调 LLM 产出 5 键判定；失败/超时/低置信置 null，结算自动回退纯 SQL（测试覆盖）
- [ ] SQL 结算：semantic_verdict 只做 ±1/±2 微调 + redline 拒绝；不碰 passed、不碰 L 级门槛；灰度三态默认 shadow
- [ ] 前端只提交证据 + 语义观测，不持判定权；SW 升版；三副本逐字节同源
- [ ] 真机：shadow 模式下剧情 start/step/state 闭环不回退、判定观测落 trace；enforce 切换须用户拍板
- [ ] 两张地图登记；任务归档（真机未过不得勾 `[x]`）

## 变更记录

- 2026-12-09 创建：领号 TASK-0125（next_id 125→126，写回提交 b58e0c6），B 方案经两轮用户确认。
