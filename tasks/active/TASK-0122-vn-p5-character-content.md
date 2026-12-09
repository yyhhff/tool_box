# TASK-0122 Étrangère VN P5：七角色专属内容落地

- **状态**：进行中（方案 2026-12-09 已逐条确认；内容/呈现层开工；Inès 台词待敏感性签字后写）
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
  - 真机 4.3/4.5/4.7：第二受邀邮箱 2273508857@qq.com 已于 2026-12-09 核验在白名单且有 end_users 记录（可用）
- **用户确认日期**：2026-12-09

## 子任务

- [x] 用户对方案拍板（① 台词+呈现 ② 专属事件优先 ⑤ 先出复核清单签字 ⑦ 提供第二邮箱）
- [x] 方案确认后由协调方拆分子任务、分派多角色并行（content-a / content-b / qa-redline 三角色）
- [x] 6 角色 13 组 `character_lines` 内容落地（Anaïs/Chloé/Yuna 9 组 + Léa/Manon/Margot 4 组）；Inès 未写
- [x] 前端呈现层：角色名 + 法语台词 + 中文小字 + 成功/失败回应 + 结局只读预览；内部 id 收进验收详情
- [x] 三副本同源同步（`vn_events.json` 三份逐字节一致）+ golden 58/58 + VN 92/92
- [x] Inès 敏感性复核清单用户签字（2026-12-09 用户裁定第 4 点放宽 + 好感按写作原则处理；视为清单签字）
- [ ] 用户提供第二受邀邮箱（⑦，补验 4.3/4.5/4.7）
- [x] 按新口径补写 Inès 2 组台词（bibliotheque L1 vous 期 + ines_tu_shift 改口特例），判定规则未动
- [x] 主理人裁定既有冻结冲突（2026-12-09 用户三句裁定：①你问她答 ②改回您 ③Manon 以 3 级为准；已落地 + QA 32 断言 PASS + commit 09516b5）
- [ ] 后期规划：LLM 语义判断用户意图 + 角色主体感受动态调好感（用户 2026-12-09 明确列入，本版不动规则）
- [ ] 真机验收 + 归档

## 验收标准

> 每条验收标注状态：`[x]` 已完成并真机验收 / `[~]` 开发完成或自测通过、待真机 / `[ ]` 未完成。

- [~] 7 角色各有专属 `character_lines`（15 组），风格与 GDD R1 设定一致；Inès 2 组按新口径（开发完成，待真机）
- [x] 结局 character_text map 填满 7 角色，沿用共享骨架（冻结资产未改，逐字校验通过）
- [~] Inès 敏感性红线守住：第 4 点按用户新口径放宽（礼貌好奇可问/冒犯贴合人物反应），头巾不作奖励或物件；冻结资产 3 处冲突已按用户裁定落地（自测通过、待真机）
- [x] 三副本同源逐字节一致、golden 58/58、VN 专项 92/92、配置契约 18/18、前端 180/180（自测通过）
- [ ] 真机可玩性与角色区分度验收通过（P5 已上线核验全绿；匿名闸门 4.7 第一组真机 PASS；4.3/4.5/4.7 因 OTP 会话失效+429 限流挂起，用户决定之后再做）

## 变更记录

- 2026-12-09 领号 TASK-0122（next_id 122→123 原子领号）；主理人完成现状核查，任务卡停在「待方案确认」。
- 2026-12-09 用户要求先做建设里程图、放到产品之前直观呈现后续计划：产出 `docs/VN_BUILD_ROADMAP.md` 并在 README「产品理念」之前插入里程图入口，会话内以 inline SVG 呈现；里程图为 P5 及各后续阶段提供总览锚点。
- 2026-12-09 方案确认后开工：content-a/content-b/qa-redline 三角色并行；6 角色 13 组台词合并入 `vn_events.json`，`content_version` 1.0.0-p4→1.0.0-p5；Manon 新增台词按 `tu_shift_level=3` 统一为 vous（冻结基线不动）。
- 2026-12-09 前端 `vn.js` 增角色名/法语台词/中文小字/结局预览，内部 id 收进验收详情；`styles.css` 增 `.vn-*` 样式；两部署包 `export_static_data.py` 增 `vn_defs()` 同源投影，补齐 `deploy_workbuddy/data/input/{vn_events,vn_affinity}.json`。
- 2026-12-09 QA 静态复核产出 `data/cache/p5_redline_review.md`：8/10 安全、0 直接触碰硬红线；遗留 KNOWN_GAP-01/02 + Manon tu/vous 口径冲突，均属冻结资产，登记待主理人裁定，P5 不自行修改。
- 2026-12-09 自测：前端 180/180 + 云副本 144/144；VN 专项 92/92、golden 58/58、配置契约 18/18（含 P5 新增 2 例）；后端全量 620 例中 6 个 onnxruntime 环境错误（非 P5 回归）。
- 2026-12-09 收口同源：补齐云副本 `VN_ROADMAP_DEFS` 与 `vnRoadmapDefs` 导出，三份 `static-data.js` md5 一致；`vn.js` 三份一致、`vn_events.json` 三份逐字节一致。
- 2026-12-09 用户对敏感清单第 4 点裁定：允许礼貌好奇提问（家庭/信仰/饮食/头巾打理），好感由「用户意图 + Inès 主体感受」判断为写作原则、不动规则，恶意冒犯可问但贴合人物反应，脏话可出现；唯一硬边界=网络安全攻击/服务稳定性。LLM 语义判定列入后期规划。清单新增第五节、第 1 条写法对齐（头巾可作好奇对象但不作物件）。
- 2026-12-09 按新口径补写 Inès 2 组 `character_lines`（bibliotheque L1 vous 期 + ines_tu_shift 改口特例），共 15 组；`content_version` 保持 `1.0.0-p5`、判定规则零改动。配置契约新增 1 例（19/19），VN 专项 41/41、golden 58/58、双前端 180/144、三副本同 md5。未发布、未真机。
- 2026-12-09 用户三句裁定三处冻结冲突（①你问她答 ②改回您 ③Manon 以 3 级为准），并同意两处一致性尾巴（GDD:167 例句、Inès 中文小字）。design-strategist+quality-lead 并行：只改展示台词、判定字段零改动、content_version 仍 p5；三副本 vn_events.json md5 a8237427…、static-data.js ×3 md5 3a8203e3…、vn_defs.json ×2 一致。QA 32 断言全过（门控 CONCERNS→PASS）、golden 58/58、VN 95/95、双前端 180/144。子仓库 commit `09516b5`（9 文件，含历史未跟踪 GDD 文档入库）。**未 push、未发布、未真机**：真机 4.3/4.5/4.7 待执行，P5 上线后需另跑回归。
