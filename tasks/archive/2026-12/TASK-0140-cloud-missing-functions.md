# TASK-0140 补齐云端缺失表与函数：根治手机端 could not found the table/function 报错

- **状态**：已完成（云端表/函数齐备 + 8篇语料 + 函数级烟测 + 真机四RPC全通过）
- **优先级**：高
- **项目**：tools/french-learner
- **创建日期**：2026-12-11
- **完成日期**：2026-12-11

## 原始需求

用户 2026-12-11 真机反馈：手机登录后弹错 "could not found the table / function"。要求提高质量标准，先修报错。用户在本轮 AskUserQuestion 选定范围「先修报错 + 提主入口」。

## 需求分析

- **目标**：前端 rpcCall 的 4 个函数 + 依赖表在云端补齐，手机端相关功能不再报错。
- **根因（已确证）**：云端（wbapp_EJ9n73H0NPfXIMXefG2J9F）只有 7 张表（dialogue_turns/families/invited_emails/review_logs/vn_runs/vn_trace/word_cards），单账号迁移时只建了剧情+登录，阅读/输入/发音/语法模块的表和函数没上云。
  - 缺失函数：`collect_input_words`（api.js:915）、`complete_reading`（api.js:924）、`log_grammar_error`（api.js:279）、`upsert_pron_progress`（api.js:909）
  - 缺失表：input_texts、input_words、reading_logs、pronunciation_progress（word_cards/review_logs 已有）
- **真相源**：本地 `deploy_workbuddy/backend/db.py`（表 DDL 98-210 行，collect_input_words 1295 行）。
- **涉及数据**：云端新增表+函数，无本地数据文件变更。

## 方案（已确认）

- **实现思路**：从本地 db.py 提取权威定义，产出单一可上云 SQL 脚本（幂等建表+建函数+GRANT），主理人统一上云执行并只读核验，再真机逐项点过。
- **风险与限制**：函数签名/返回结构必须与前端调用契约完全一致；幂等去重；参照 vn_* 函数权限设置。
- **用户确认日期**：2026-12-11

## 子任务

- [x] 1. backend-cloud-dev 产出 `docs/generated/cloud_missing_tables_functions.sql` + 本地静态校验（22 通过/0 失败）
- [x] 2. 主理人评审脚本（参数/返回/幂等/权限）
- [x] 3. 上云执行 + 只读核验：6 表 + 10 RLS 策略 + 16 索引 + 4 函数，函数参数与前端契约完全一致
- [x] 4. 真机逐项验证：`tests/e2e/rpc_smoke_e2e.sh` 用持久化会话真实调用 4 RPC 全通过；函数级烟测（模拟 uid）返回结构全部符合契约
- [x] 5. 语料灌入：8 texts / 48 lines / 60 words（A1/A2/B1/B2 每档 2 篇样本），烟测数据已清理干净
- [x] 6. 归档 + 地图/日志更新 + Git

## 验收标准

- [x] 云端 4 函数存在且参数与前端一致；6 表存在（input_texts/input_lines/input_words/reading_logs/pronunciation_progress/grammar_error_log）
- [x] 真机：手机端 4 RPC（collect_input_words/complete_reading/log_grammar_error/upsert_pron_progress）全部调用成功，无 "could not found table/function"
- [x] 回归：既有表数据完好（dialogue_turns=60, vn_runs=20, vn_trace=19），烟测残留清零

## 收口记录（2026-12-11）

- **灌入手法突破**：`db_exec_sql` 的 `parameters` 可直接传**结构化 JSON 数组**（`parameters:[[{...}]]`），`$1::jsonb` 正确解析，含 `\n`/法文重音/中文均无损。彻底规避超长 base64 手工复制损坏的历史坑。
- **函数烟测**：用 `set_config('request.jwt.claim.sub', <合法UUID>, false)` 模拟登录态（SECURITY DEFINER 函数要求 auth.uid() 非空），单条 WITH CTE 内串起 4 函数调用一次验完。
- **真机**：`tests/e2e/rpc_smoke_e2e.sh`（新增）在 `yaya-e2e` 持久会话内 import cloud.js，用 `getCloud().database.rpc()` 真实调用 4 函数，`SMOKE|PASS`。
- **数据卫生**：函数级用测试 UUID、真机用测试账号产生的烟测记录（生词卡/阅读/语法/发音/word_card_id 回写）已全部精确清理，业务表归零。
- **已知范围**：语料为每档 2 篇共 8 篇样本（足以验证 RPC 链路）；全量 106 篇未灌入，作为内容层后续任务，不阻塞本报错修复。
