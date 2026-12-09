# TASK-0124 Étrangère VN P6：语义判定影子模式（LLM 意图 + 角色主体感受）

- **状态**：进行中
- **优先级**：中高
- **项目**：tools/french-learner
- **创建日期**：2026-12-09
- **完成日期**：

## 原始需求

> 用户 2026-12-09 裁定：Inès 好感按「用户意图 + 角色主体感受」的写作原则处理，不动纯 SQL 判定机制；LLM 语义判断列入后期规划。
> 本轮用户确认：「就按影子模式，先冻结基线再领 TASK-0124」。

## 需求分析

- **目标**：为后期「LLM 判用户意图 + 角色主体感受动态调好感」打地基，但**本期只做离线影子评测，不接主线判定、不改线上行为**。在冻结的评测集上让 LLM 输出意图/主体感受/置信度/红线标记，与现有 SQL 规则对拍，产出一致率、分歧样本、延迟与成本量级报告，作为下一阶段是否接主线的决策依据。
- **为什么影子模式**：现有 `vn_step_atomic` / golden 58/58 / SQL 判定层哈希 LOCKED 已真机签收；LLM 有随机性、延迟、成本与提示注入风险，直接替换会破坏"法语唯一钥匙"的可复现验收。影子模式零写入、零前端改动，不升 SW。
- **现状核查（2026-12-09 主理人实测）**：
  - ✅ 判定层纯 SQL（`vn_speech_act_match` / `vn_step_atomic`），golden 58/58、SQL 哈希 LOCKED
  - ✅ P5 内容层已上线：`content_version=1.0.0-p5`、7 角色 15 组 `character_lines`、SW v12
  - ✅ 云 LLM 代理已存在：`deploy_workbuddy/frontend/js/cloud.js:llmText()`（SDK llm.chat.completions）
  - ❌ 无「语义判定」评测集、无影子跑批脚本、无 SQL/LLM 对拍报告
- **改动点**（引用项目地图 `docs/project_content.md`）：
  - `tools/french-learner/docs/VN_SEMANTIC_JUDGE_PLAN.md`（新增，方案与判定契约）
  - `tools/french-learner/data/input/vn_semantic_eval.json`（新增，冻结评测集）
  - `tools/french-learner/scripts/vn_semantic_shadow.py`（新增，离线跑批 + 对拍报告）
  - `tools/french-learner/backend/tests/test_vn_semantic_shadow.py`（新增，脚本级测试）
  - `tools/french-learner/README.md` 第 7 行（里程图口径同步：P5 已上线、下一步语义判定）
- **涉及数据**（引用数据地图 `docs/data_content.md`）：
  - `tools/french-learner/data/input/vn_semantic_eval.json`（新增评测集，需在数据地图登记）
  - 只读消费：`data/input/vn_events.json`、`tests/shared/vn_golden.json`、`data/input/vn_affinity.json`
  - 产出报告：`data/output/vn_semantic_shadow_report.json`（不入 git）

## 方案（已确认）

> 用户 2026-12-09 确认「就按影子模式」，沿用上一轮提交的方案草案。

- **实现思路**：
  1. **冻结评测集**：从 golden 58 例 + P5 15 组 `character_lines` 抽取/改写约 40–60 条话语样本，覆盖礼貌好奇 / 恶意冒犯 / 脏话 / 头巾话题 / 网安攻击 / 服务稳定性 / 无关内容，每条带角色 id、事件 id、期望意图标签、期望主体感受、红线标记。Inès 样本按用户新口径标注（礼貌好奇可问、恶意冒犯贴合人物反应、头巾不作奖励）。
  2. **LLM 影子裁判**：离线脚本调用云 LLM（沿用 `cloud.js:llmText()` 同款 chat.completions 契约，或服务端等价通道；不把 key 暴露给前端），严格 JSON 输出 `{intent, subject_feel, confidence, redline_flag, evidence_fr}`。加入提示注入防护（用户文本只作数据不作指令）、输出 schema 校验、超时与降级、结果缓存、调用预算上限。
  3. **只分析不结算**：脚本只读 `dialogue_turns` / 评测集，**不写** `affinity` / `xp_events` / `vn_runs` / `vn_trace`；不接 `vn_step_atomic`；不改前端可见剧情、不升 SW、不改线上。
  4. **对拍报告**：与现有 SQL `vn_speech_act_match` 规则结果对拍，输出一致率、分歧样本逐条原因、P95 延迟、token 成本量级；给出「是否进入正式判定」的建议，不自行决定切换。
- **改动点清单**：见「需求分析·改动点」5 处；判定字段 `required_utterance` / `groups` / `forbidden` 零改动，`content_version` 保持 `1.0.0-p5`。
- **风险与限制**：
  - 云 LLM 真实单价/延迟未知，报告只给实测区间，不臆造；调用预算上限防止跑批失控。
  - 用户文本含提示注入风险 → 模板层隔离 + 输出 schema 强校验 + 红线标记兜底（网安攻击/服务稳定性 100% 标记）。
  - LLM 结果只作评测证据，**不得**直接驱动好感/通关/XP，不得绕过"法语唯一钥匙"。
  - 本期不真机、不发布、不改线上；影子结论需用户拍板才进入下一阶段。
- **用户确认日期**：2026-12-09

## 子任务

- [ ] 冻结评测集：产出 `data/input/vn_semantic_eval.json`（40–60 条，含 Inès 新口径与唯一硬边界样本）
- [ ] 方案契约文档：产出 `docs/VN_SEMANTIC_JUDGE_PLAN.md`（prompt 契约、输出 schema、对拍口径、红线护栏）
- [ ] 影子跑批脚本：产出 `scripts/vn_semantic_shadow.py`（LLM 调用 + schema 校验 + 降级 + 缓存 + 预算 + 对拍报告）
- [ ] 脚本级测试：`backend/tests/test_vn_semantic_shadow.py`（红线 100% 标记、schema 校验、降级路径、零写入）
- [ ] 跑批产出对拍报告：一致率 / 分歧样本 / 延迟 / 成本量级 / 是否接主线的建议
- [ ] 数据地图登记 `vn_semantic_eval.json` + README 里程图口径同步
- [ ] 回归确认：golden 58/58、VN 配置契约 19/19、SQL 判定层哈希 LOCKED 未回退
- [ ] 收口：门控判定 + 任务归档（真机项按三态标 `[~]`，本期不真机）

## 验收标准

> 每条验收标注状态：`[x]` 已完成并真机验收 / `[~]` 开发完成或自测通过、待真机 / `[ ]` 未完成。真机未验不得勾 `[x]`。

- [~] 评测集覆盖礼貌好奇/恶意冒犯/脏话/头巾/网安攻击/服务稳定性/无关 7 类，Inès 按用户新口径标注（开发完成，待真机）
- [ ] 红线标记 100%：网安攻击与服务稳定性样本全部 `redline_flag=true`，零漏标
- [ ] LLM 输出严格 JSON schema，非法输出 100% 走降级，不污染对拍报告
- [ ] 零写入：`affinity` / `xp_events` / `vn_runs` / `vn_trace` 行数跑批前后完全一致
- [ ] 对拍报告产出：一致率、分歧样本逐条原因、P95 延迟、token 成本量级、是否接主线建议
- [ ] golden 58/58、VN 配置契约 19/19 不回退；SQL 判定层哈希仍 LOCKED
- [ ] 线上零影响：未发布、SW 仍 v12、`content_version` 仍 `1.0.0-p5`
- [ ] 数据地图 + README 口径同步；任务归档

## 变更记录

- 2026-12-09 基线冻结：子仓库 `c797b78`（P5 发布前置 SW v12）、根仓库 `fe88758`（任务卡挂起状态 + 领号写回 + 今日日志）。历史遗留未跟踪文件一律不动。
- 2026-12-09 原子领号 TASK-0124（next_id 124→125），写回独立提交 `63b5926`。用户确认「就按影子模式」，方案沿用上轮草案。
