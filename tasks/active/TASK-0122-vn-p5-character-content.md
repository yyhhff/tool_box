# TASK-0122 Étrangère VN P5：七角色专属内容落地

- **状态**：待方案确认（需求分析已完成；方案确认后开工）
- **优先级**：高
- **项目**：tools/french-learner
- **创建日期**：2026-12-09
- **完成日期**：

## 原始需求

> 收口 TASK-0115/0116 后启动 VN P5。用户 2026-12-09 选择「收口 0115/0116 再做 P5（推荐）」。

## 需求分析

- **目标**：把 VN 从"7 角色共用通用接话"推进到"每个角色有专属 system prompt + reply_pool + 结局文本"，让"法语唯一钥匙"的体验有角色区分度。这是 VN_HANDOFF §5 列的最后一组硬前置。
- **现状核查（2026-12-09 主理人实测）**：
  - ✅ 通关判定规则层 `speech_act_match`（TASK-0113 已做）
  - ✅ `content_version` + 服务端权威抽签结算（TASK-0114/0116 已做，`backend/routers/vn.py`、`vn_engine.py` 大量实现）
  - ✅ 云端 SQL 权威判定 + golden 59/59 对拍（TASK-0115/0116 已做并归档）
  - ❌ **7 角色专属 system prompt / reply_pool：未做**——现有 `backend/seed.py` 的 `reply_pool` 仅为咖啡馆等通用场景，`data/input/vn_events.json` 12 个事件无角色专属台词字段
  - 🟡 结局：`vn_events.json` 有 `ending_template` 共享骨架（`shared_skeleton:true`，角色差异放 `character_text` map），map 内容未填
  - 🟡 Inès 交叉身份（穆斯林 + questioning）敏感性人工复核：未做（VN_HANDOFF §5 列为上线前必做）
- **改动点**（引用项目地图 `docs/project_content.md`）：
  - `tools/french-learner/data/input/vn_events.json`（角色专属台词/结局 character_text map，注意改 JSON 须同步 `content_version` 与 golden 对拍）
  - `tools/french-learner/backend/`（角色 prompt 装配：可能的 `vn_persona.py` 或 ai.py 扩展）
  - `tools/french-learner/frontend/js/generated/static-data.js`（若 defs 下发需重生成）
  - 三副本同源：`deploy_workbuddy/` 与 `deploy_workbuddy_cloud/` 的对应资产
- **涉及数据**（引用数据地图 `docs/data_content.md`）：
  - `vn_events.json`、`vn_affinity.json`（冻结版本真相源）
  - `tests/shared/vn_golden.json`（若 content_version 变更需重跑 58/59 对拍）
  - 云端 `vn_speech_act_match`/`vn_step_atomic`（若规则层不动则无需重执行 SQL）

## 方案（已确认）

> 2026-12-09 用户在 AskUserQuestion 逐条拍板：① 按校正做「台词+呈现」、② 专属事件优先、⑤ 先出 Inès 复核清单签字、⑦ 用户提供第二邮箱。其余 ③④⑥⑧ 按默认。

**现状校正（出方案前实测，纠正任务卡原核查的三处错误）**：
- ❌ 原写"7 角色 system prompt / reply_pool 未做"——错。VN 剧情模式是纯 SQL 规则判定（`vn_engine.py`/`routers/vn.py` 无任何 LLM 调用），`reply_pool` 属「对话陪练」（`seed.py`/`ai.py`），与 VN 无关。
- ❌ 原写"结局 character_text map 未填"——错。7 角色结局文本已填齐（`title_zh`/`title_fr`/`ending_line_fr`），`content_version=1.0.0-p4`，三副本（`data/input`、`deploy_workbuddy_cloud`）一致。
- ✅ 真正缺口：12 个事件 `text_template` 为场景通用句（无 `character_lines` 分支、无 `{{character}}` 占位）；前端 `vn.js` 只渲染 `event_id`/`pattern_id`/`choice_id`，不显示台词与角色名。

- **实现思路**：不改判定规则（守住"法语唯一钥匙"——玩家必须自己产出法语），只在**内容层 + 呈现层**做角色区分度。给事件补按角色分支的静态法语台词（`character_lines`，按 `tone_pref`/`tu_shift_level` 写），前端渲染角色名 + 台词 + 中文小字 + 结局。专属事件优先（Inès/Léa/Manon/Margot 4 个），通用事件按 `slots.character` 白名单补，约 60–90 句。一次性 7 角色，不分批。
- **改动点清单**：
  - `data/input/vn_events.json`：12 事件补 `character_lines`（仅白名单内角色）；`content_version` 1.0.0-p4 → 1.0.0-p5
  - 生成脚本产出台词投影注入 `frontend/js/generated/static-data.js`（注意 `vnDefs` 源在 `data/input/vn_defs.json`，重跑不可丢）
  - `frontend/js/views/vn.js`：渲染角色名 + `intro_cn` + `npc_lines_fr`（中文小字）+ `success/fail` + 结局 `character_text`
  - 三副本同源：`data/input`、`deploy_workbuddy/`、`deploy_workbuddy_cloud/`
  - `tests/shared/vn_golden.json`：判定组不变则结果应一致，复跑确认不回退
  - 新增 `docs/VN_INES_SENSITIVITY_REVIEW.md`（⑤ 签字前置）
- **风险与限制**：
  - Inès 敏感性复核签字前不写她的台词（⑤ 硬前置）
  - 不动 `required_utterance`/`groups`/`forbidden` 任何判定字段——AI 不代说法语
  - `content_version` 变更触发双版本校验，golden/三副本必须同步
  - 真机 4.3/4.5/4.7 需用户提供第二受邀邮箱（⑦ 待提供）
- **用户确认日期**：2026-12-09

## 子任务

- [x] 用户对方案拍板（① 台词+呈现 ② 专属事件优先 ⑤ 先出复核清单签字 ⑦ 提供第二邮箱）
- [ ] Inès 敏感性复核清单用户签字（⑤ 硬前置，签字前不写 Inès 台词）
- [ ] 用户提供第二受邀邮箱（⑦，补验 4.3/4.5/4.7）
- [ ] 方案确认后由协调方拆分子任务、分派多角色并行
- [ ] 7 角色 system prompt + reply_pool 内容落地（独立 markdown 素材 → 编码会话集成）
- [ ] 结局 character_text map 填充（沿用共享骨架，不写 7 套分支）
- [ ] 三副本同源同步 + golden 对拍回归
- [ ] 真机验收 + 归档

## 验收标准

> 每条验收标注状态：`[x]` 已完成并真机验收 / `[~]` 开发完成或自测通过、待真机 / `[ ]` 未完成。

- [ ] 7 角色各有专属 prompt 与 reply_pool，风格与 GDD R1 设定一致（直率/含蓄/俏皮等节奏差异可感知）
- [ ] 结局 character_text map 填满 7 角色，沿用共享骨架
- [ ] Inès 敏感性红线守住（hijab 不作奖励、vous→tu 突发式、不摘巾）
- [ ] 三副本同源 diff 空、golden 对拍不回退（content_version 变更则重跑 58/59）
- [ ] 真机可玩性与角色区分度验收通过

## 变更记录

- 2026-12-09 领号 TASK-0122（next_id 122→123 原子领号）；主理人完成现状核查，任务卡停在「待方案确认」。
- 2026-12-09 用户要求先做建设里程图、放到产品之前直观呈现后续计划：产出 `docs/VN_BUILD_ROADMAP.md` 并在 README「产品理念」之前插入里程图入口，会话内以 inline SVG 呈现；里程图为 P5 及各后续阶段提供总览锚点。
