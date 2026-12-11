# TASK-0138 云端 global_forbidden 对齐权威源（修 doctor_headache 41005）

- **状态**：已完成（开发+自测+云端上线+云端函数级真机验证完成；完整 UI 剧情到 doctor 幕标 `[~]` 未单独跑）
- **优先级**：高
- **项目**：tools/french-learner
- **创建日期**：2026-12-11
- **完成日期**：2026-12-11

## 原始需求

修遗留 bug（今日日志「附带发现（未修）」）：`doctor_headache` 幕要求说 "j'ai mal"，但全局 forbidden 含 "j ai mal"，normalize 后冲突 → 该幕按设计句会触发 41005。用户 2026-12-11 确认按「根因对齐权威」方案修复。

## 需求分析

- **目标**：云端 `vn_frozen_cfg().global_forbidden` 与权威源（Python `vn.py` + golden）一致，根治跨幕局部 forbidden 误提升为全局禁词导致的同类误杀。
- **改动点**（引用项目地图 `docs/project_content.md`）：
  - 云端 SQL 函数 `vn_frozen_cfg()` 的 `global_forbidden` 值（当前硬编码 34 条）
  - 定义源 `tools/french-learner/docs/VN_SQL_RULES_MIGRATION.md`（§4.7）
  - 派生 `docs/generated/vn_semantic_sql_full.sql` / `vn_semantic_sql_steps/step_*.sql`
  - golden 契约 `tests/shared/vn_golden.json` / `docs/generated/vn_sql_rules_expected.json`
- **涉及数据**（引用数据地图 `docs/data_content.md`）：VN 规则配置为冻结源，改后需升 `affinity_config_version` 否则双版本校验拒；当前 doctor_headache golden 期望 `passed:true`、forbidden_hits 为空。

## 根因（已确证）

- 云端 `vn_frozen_cfg().global_forbidden` 硬编码 34 条，是「所有事件所有 pattern 的局部 forbidden 无差别并集」。其中 `premier_kilometre`（跑步幕）的 `"j ai mal"` / `"je suis malade"` 被误提成全局禁词，一票否决 `doctor_headache` 幕必说的症状句。
- Python 权威逻辑（`backend/routers/vn.py:104-112`）只从 consent.required_patterns + affinity.flag_set_patterns 收集 forbidden，算出 **4 条**（haha / je rigole / lol / mdr，笑场词）；golden 中 "jai mal a la tete depuis hier" 期望 `passed:true`、forbidden_hits=[]。
- 结论：Python 权威与 golden 都判该句应过，只有云端 SQL 配置错误。其余 30 条本就是各事件局部 forbidden、局部已判，全局化纯属多余且有害。

## 方案（已确认）

> 用户 2026-12-11 确认「根因对齐权威（推荐）」。

- **实现思路**：
  1. 云端 `vn_frozen_cfg().global_forbidden` 从 34 条改为权威 4 条（haha / je rigole / lol / mdr）。
  2. 重定义云函数后，golden 全量对拍不回退；doctor_headache 用设计句真机 `code=0`。
  3. 如需升 `affinity_config_version` 才能生效，按 runbook 同步（注意双版本校验）。
- **改动点清单**：
  - 云：`CREATE OR REPLACE FUNCTION vn_frozen_cfg()` 改 global_forbidden 值（用户确认后逐条执行）
  - 本地文档源：`docs/VN_SQL_RULES_MIGRATION.md` §4.7
  - 派生 SQL：`docs/generated/vn_semantic_sql_full.sql`、`vn_semantic_sql_steps/step_*.sql`
  - golden：`tests/shared/vn_golden.json`、`docs/generated/vn_sql_rules_expected.json`（若含 global_forbidden 断言需同步）
- **风险与限制**：
  - 需上云重定义函数（用户逐条确认后执行），属云控制台操作。
  - 改 global_forbidden 可能影响其它依赖全局禁词的幕；须 golden 全量回归验证不回退。
- **用户确认日期**：2026-12-11

## 子任务

- [x] 1. 生成权威 4 条 global_forbidden 的 SQL 变更脚本 + 本地文档/派生/golden 同步（安全性验证：30 条全被局部 forbidden 覆盖，删除零风险）
- [x] 2. golden 全量对拍 58/58 PASS，质量门 PASS；doctor 设计句 global_hit=False、笑场句仍命中
- [x] 3. 上云重定义 vn_frozen_cfg（明文 sql 成功），只读核验云端=4 条；云端 vn_speech_act_match 实测 design 句 passed:true/forbidden_hits:[]
- [~] 4. 完整 UI 剧情推进到 doctor 幕用设计句 code=0——未单独跑（剧情随机抽幕+daemon 不稳，成本高）；以云端真实 PG 函数级验证替代，见验收

## 验收标准

- [x] 云端 global_forbidden = 权威 4 条，local docs/generated/golden 一致
- [x] golden 全量对拍不回退，doctor_headache 期望 passed:true
- [x] 云端真实 PG 函数级验证：`vn_speech_act_match('jai mal a la tete depuis hier', doctor pattern, {})` → passed:true / forbidden_hits:[]（41005 的两个触发条件 global_hit、forbidden_hits 都不满足）
- [~] 完整 UI 剧情到 doctor 幕真机 code=0：未单独跑，标 `[~]`（与 consent 闸门同类处理）。规则层真值已由云端真实执行验证，UI 链路在 TASK-0136 已验过（当时用绕开句）

## 变更记录

- 2026-12-11 创建，领号 0138
