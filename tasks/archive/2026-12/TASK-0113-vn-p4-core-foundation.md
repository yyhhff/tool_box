# TASK-0113 Étrangère P4 核心地基（契约定稿 + 规则层 + golden + 两个 JSON）

- **状态**：已完成（开发完成 + 自测通过；真机验收 A8 待上层接线后另验）
- **优先级**：高
- **项目**：tools/french-learner
- **创建日期**：2026-12-08
- **完成日期**：2026-12-08

## 原始需求

- 用户原话（工作室推进链）：`确认` → 方向选「进入 P4 预制作」→ 方案四项拍板全按推荐。
- puter 拍板：①成就 code = `pain_chaud`；②面包 flag = `bought_bread`（ASCII 通用名）；③开放项按推荐全收口；④开工范围 = **P4 核心地基（S1–S5）**。
- 不进本轮范围：S6–S13（服务端 DDL/RPC、云 shim、前端接线、端到端烟雾）——另起任务。

## 需求分析

- **目标**：把冻结设计转化为可落地的核心资产——`vn_step_atomic` 契约定稿、`speech_act_match` 规则层（Python + JS 孪生）、golden（N=14）、两份 JSON，满足 P5 出口 #2/#3，为 20+ 人日全量制作解锁闸门。零设计层改动。
- **改动点**（引用项目地图 `docs/project_content.md`）：
  - `tools/french-learner/backend/speech_act.py`（新，规则层，权威判定）
  - `tools/french-learner/backend/vn_engine.py`（新，tick/PRNG/抽签/flags 纯核心）
  - `tools/french-learner/frontend/js/vn_engine.js`（新，JS 孪生，仅渲染预测/互测）
  - `tools/french-learner/data/input/vn_events.json`（新，8 族白名单 + 12 事件）
  - `tools/french-learner/data/input/vn_affinity.json`（新，7+1 角色 + consent 双闸 + 15 句池）
  - `tools/french-learner/tests/shared/vn_golden.json`（新，14 对象唯一真源）
  - `tools/french-learner/scripts/vn_dual_check.py`（新，JS/Python 双端互测驱动）
- **涉及数据**（引用数据地图 `docs/data_content.md`）：
  - `data/input/vn_events.json` / `vn_affinity.json`：静态配置，服务端权威副本 + 前端只读导出
  - `tests/shared/vn_golden.json`：golden fixture，双端共读

## 方案（已确认）

> 四位一体方案由 engineering-lead / quality-lead / design-strategist 三成员并行产出、主理人收口，用户 2026-12-08 确认。

- **实现思路**：
  - `speech_act_match(user_text, pattern, recast=None, *, slots=None, turn_count=0) -> MatchResult`：归一化 `nfkc_lower_ascii_fold_strip_punct` → group any_of → min_hits(all_groups) → forbidden 一票否决（fail-closed，优先于 branch_on_match）→ on_fail 仅 remediation|defer_flag_no_penalty；recast 只出证据/重述、不参与判定。
  - JS 孪生 `speechActMatch(userText, pattern, recast, {slots,turnCount})`：零构建 ESM export，仅渲染预测 + 双端互测，前端不持判定权。
  - `vn_engine.py`：tick/PRNG(种子可复现)/条件过滤抽签/flags 单调置位/双速 phase_gate（`advance_mult` + `advance_mult_inner` + `phase_gate`），`inner!=null ⟺ phase_gate!=null`。
  - 契约 `vn_step_atomic`：入参 `{run_id, choice_id, dialogue_turn_ids, user_text_evidence, idempotency_key, client_version, content_version, affinity_config_version, step_no}`；出参只读含 `flags_set[]`/`branch_ref`；错误码 41001–41009（41007 保留不分配）；幂等 `UNIQUE(run_id,idempotency_key)` + 首次响应快照，`replay == {**first, replayed:true}`。
  - XP 口径（方案 A）：XP 唯一发放源 `/api/chat`；`xp_granted = min(本步通过 speech_act_match 的 dialogue_turn_ids 数 ×3, 12)`，只读回传、零 xp_events 写入。
  - `vn_affinity.json`：7 romanceable (chloe/anais/ines/yuna/lea/manon/margot) + friend sam；consent 双闸对象数组 + 15 句池（只收 agree_text_id）；⑧ missing_doc branch_on_match（forbidden 优先）；ASCII 注记：`anaïs`(带 ï) 为非规范写法，规范键以 §9.2 为准。
- **改动点清单**：见上「改动点」。三副本同构（deploy_workbuddy / deploy_workbuddy_cloud）**不在本轮**，留 S6–S13。
- **风险与限制**：
  - JS/Python 归一化字节级一致（é/è→e）需 golden 覆盖，禁止 flaky 重跑碰运气。
  - `bought_bread`/`yuna_sincere`/`missing_doc` flag 进 whitelist 须升 `affinity_config_version`。
  - `conditions.affinity {manon:[2,5]}` 标 `semantics: affinity_point_band` + non-authoritative，判定代码零引用。
  - 成就 code 采用 `pain_chaud`（GDD §4+§5.1 双处冻结）。
- **用户确认日期**：2026-12-08

## 子任务

- [ ] S1 `vn_step_atomic` 契约定稿落文档（入参/出参/错误码/幂等/双版本/flags_set+branch_ref/xp_granted），§9.2 锚点核对
- [ ] S2 `speech_act_match` Python 规则层（backend/speech_act.py）：归一化 + all_groups + forbidden 否决 + branch + on_fail + 槽位注入 + consent 审计标签
- [ ] S3 JS 孪生（frontend/js/vn_engine.js）+ `scripts/vn_dual_check.py` 双端互测驱动（唯一真源 golden）
- [ ] S4 `vn_engine.py` 纯核心（tick/PRNG/抽签/flags 单调/双速 phase_gate/cross_ref 占位）
- [ ] S5 两份 JSON 定稿（按 §9.2 锚点填值、15 id、consent 双闸对象数组、missing_doc flag、ASCII gate、批注 12 事件）
- [ ] golden manifest `tests/shared/vn_golden.json`（N=14 逐对象列名：11+⑤b+consent 双闸）
- [ ] 单元自检：规则层正反例/边界/forbidden/槽位 + 双端同构 + JSON schema 断言
- [ ] 收尾：验收逐条自查 → 归档 → 看板/地图/经验库同步 → 提醒 git

## 验收标准

> `[x]` 已完成并真机验收 / `[~]` 开发完成或自测通过、待真机 / `[ ]` 未完成

- [~] A1 规则层 golden N=14 全绿（11 样例 + ⑤b + consent_L2_L3 + consent_L3_L4，逐对象列名），正/反/边界/forbidden/槽位四类齐全——主理人实跑 58/58 门控例 PASS
- [~] A2 JS/Python 双端对同一 (user_text, pattern, recast) 逐例输出四元组全等，`vn_dual_check.py` 一条命令双绿且 forbidden 假阳性=0——主理人实跑 58/58 PASS、假阳性守卫全绿
- [~] A3 契约文档含全部字段：入参 9 项、出参含 flags_set/branch_ref/xp_granted、错误码 41001–41009（41007 标保留）、幂等快照比对法、双版本校验——逐行核对 VN_P4_CONTRACT.md 通过
- [~] A4 两份 JSON：7+1 id 与 §9.2 锚点逐一吻合、`lucie` 零命中、双速 `inner!=null ⟺ phase_gate!=null`、consent 双闸为对象数组、15 句池只收 agree_text_id、⑧ missing_doc 为 branch_on_match 且 forbidden 优先——主理人 JSON 解析核对通过
- [~] A5 ASCII gate：所有 P4 新写 id/flag/code/choice_id 匹配 `^[a-z0-9_]+$`，冻结闸 id consent_L2_L3/L3_L4 为显式例外，`anaïs` 仅以注记形式出现（非键）——单测固化通过
- [~] A6 golden N=14 中 `pain_chaud`（成就）、`bought_bread`（flag）按拍板值落地——JSON 解析核对通过（events: pain_chaud×1/bought_bread×1/lucie×0）
- [~] A7 自测通过：后端 VN 38/38、前端单文件 12/12、前端全量 144/144、后端全量 562/562（排除 6 个既有 test_baseline_audio onnxruntime 兼容 error，与 VN 无关）；三副本未触碰
- [ ] A8 真机验收（用户）——本任务为纯逻辑/配置地基，待上层接线后端到端真机

## 变更记录

- 2026-12-08 创建；三项拍板按推荐收口；范围锁定 S1–S5。
- 2026-12-08 裁定 QA 缺口 1：`speech_act_match` 返回键补第 10 键 `flags_set: string[]`（branch_on_match 命中→flag 列表，forbidden 优先/无 branch/槽位未注入/consent 例→[]，多 branch 按配置顺序），Python + JS 两端都产出，双端互测四元组直接取值、不做兜底抽取。
- 2026-12-08 裁定 QA 缺口 2（**新增设计层开放项 D1**）：GDD R1.6b B.2 的 `Je voudrais vous voir plus souvent. Ça vous va ?` 标 expect=pass_L2，但 consent_L2_L3 的 g_request 冻结短语/正则仅 tu 形（无 `ça vous va`），按冻结 pattern 逐字实现必 fail。本轮**不改冻结 pattern**：该 golden 例标 `contract_gap:true` + `dual=false` 不进四元组门控，另加可判定 vous 例 `Je voudrais vous voir plus souvent. Ça te va ?` 断言 passed=true。D1 待后续设计侧裁定是否修订 GDD R1.6b 补 g_request vous 形（若修须升 affinity_config_version），不阻塞本轮。**缺口 1/2 已于本日关闭**（ENG 落 10 键、QA 删兜底；ENG 撤销 vous 超集回冻结短语）。
- 2026-12-08 裁定 QA 缺口 4（关闭）：冻结闸 id `consent_L2_L3/L3_L4` 含大写 L 是 GDD R1.6b 审计标识、逐字沿用；ASCII gate 限定 P4 新写运行时标识，冻结 id 单测固化例外，不改成小写。
- 2026-12-08 裁定 QA 缺口 3（**修复中，真实红线漏洞**）：冻结短语撇号写法混用（`jai`/`daccord` 黏合 vs `c est`/`je n en veux pas` 空格），现归一化 `c'→空格、其余黏合` 只覆盖黏合写法，自然法语 `Je n'en veux pas`→`je nen veux pas` 命中不了 forbidden 短语 `je n en veux pas`——玩家用撇号即可绕过红线 2 的 forbidden 一票否决（fail-closed 破口）。派 ENG 根因修复：短语匹配层加「去空格等价」folded 归一，不改冻结短语、双端字节一致；修复后 QA 把 g01_gap_01 从 dual=false 升级为正式门控例（57→58），复跑假阳性=0。
