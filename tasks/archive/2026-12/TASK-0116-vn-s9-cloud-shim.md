# TASK-0116 Étrangère VN S9 前端接线 + 云 shim 改造（方案B：判定下沉 SQL）

- **状态**：已完成（开发完成 + 自测全绿 + 云端 golden 59/59 对拍签字；2026-12-09 AI 浏览器真机 start/step/state 闭环 + 幂等通过）
- **优先级**：高
- **项目**：tools/french-learner
- **创建日期**：2026-12-08
- **完成日期**：2026-12-09

## 原始需求

> 继续，先做 S9 前端接线和云 shim 改造

用户后续拍板：
- step 路线 = **方案B：判定下沉 SQL**（把 speech_act_match 规则层移植进云数据库 PL/pgSQL，vn_step_atomic 内部只认 auth.uid()、GRANT 给 authenticated），接受云端仅 plpgsql（无 unaccent）需手写重音/NFKC 映射表。
- chat.py 不回传 turn id 硬前置 = **一并修**（本地 chat.py 透传 + 云 cloudChat shim 补 id）。
- 两个次要项按推荐收口：XP 口径沿用现状（VN 只读 xp_granted、零 xp_events 写入）；consent agree_text_id 用 defs 下发池内 id 做按钮选择。

## 需求分析

- **目标**：把 Étrangère 从"后端权威代码 + 云 SQL 已就绪但前端未接线"推进到"浏览器可玩、判定在云数据库内完成"。
- **改动点**（引用项目地图 `docs/project_content.md`）：
  - `tools/french-learner/frontend/js/views/vn.js`（新增）、`index.html`、`main.js`、`views/growth.js`、`store.js`、`sw.js`、`entry.contract.test.mjs`
  - `tools/french-learner/backend/routers/chat.py`（回传 user_turn_id）
  - `tools/french-learner/deploy_workbuddy_cloud/frontend/js/api.js`（shim 注册 5 端点；step 最终为 RPC 直调，Bearer 方案作废）
  - `tools/french-learner/deploy_workbuddy_cloud/content_pipeline/export_static_data.py` + `frontend/js/generated/static-data.js`（vnDefs + 版本 fail-fast）
  - 云包补齐 5 资产：frontend/js/vn_engine.js、backend/speech_act.py、backend/vn_engine.py、data/input/vn_{events,affinity}.json
  - 云数据库：`vn_speech_act_match()`/`vn_normalize()` 新函数、`vn_step_atomic()` 改造、GRANT 调整
- **涉及数据**（引用数据地图 `docs/data_content.md`）：
  - `vn_events.json`、`vn_affinity.json`（冻结版本真相源，`content_version`/`affinity_config_version`）
  - `vn_runs`/`vn_trace`（TASK-0115 已建）、`dialogue_turns`（权威文本按 turn id 回表）
  - `tests/shared/vn_golden.json`（58 例门控，SQL↔Python↔JS 三方对拍）

## 方案（已确认）

- **实现思路**：方案B——判定规则层下沉 SQL，客户端永不提交 affinity/XP/flag/passed；start/reset/simulate/state 走云 DB/RPC（authenticated）。**2026-12-08 架构收敛**：step 也改为前端直调云 RPC（`rpcCall('vn_step_atomic')`，不经后端、无 Bearer），SQL 函数内按 auth.uid() 守 owner 门并回表读 dialogue_turns.owner_id 取权威文本。原"后端 Bearer 透传"方案作废。
- **改动点清单**：
  1. P1 turn id：本地 chat.py 透传 user_turn_id；云 cloudChat shim 合并 id 进响应（云后端 chat.py 不动）
  2. P2 SQL 规则层：vn_normalize/vn_speech_act_match PL/pgSQL（手写重音 + 全角映射）；vn_step_atomic 内认 auth.uid()、读 dialogue_turns 权威文本、跑判定、写 trace；GRANT authenticated；golden 58 例三方对拍
  3. P3 前端接线：views/vn.js + tab 入口 + store 子状态 + sw.js 登记 + 基线 11→12；云 shim 5 端点（step 直调 RPC）；export_static_data 生成 vnDefs fail-fast；云包补 5 资产
  4. P4 验收：本地后端 94 例（含 chat turn id 2 例）、双端 golden 58、两端前端各 144、云后端 18、红线扫描、云 SQL 只读核验；真机收码闭环标 [~]
- **风险与限制**：
  - SQL 归一化字符集有限（仅冻结语料字符），新字符需补映射表；golden 58 例对拍是唯一放行门
  - 无 Backend Bearer 链路（已作废）；身份闸门在 SQL RPC 内，anon 无 EXECUTE 权限
  - start 的 p_state_json 仍作为初值占位传入；step 结算已完全不读客户端 state/response，初值夹逼留后续迭代
  - VN 复用 /api/chat 的真实 +3 XP + VN 只读 xp_granted，口径叠加（现状沿用）
- **用户确认日期**：2026-12-08

## 子任务

- [x] 领号登记（本文件）+ next_id 116→117
- [x] P1：chat.py 回传 user_turn_id + 云 cloudChat shim 补 id（本地 94 例中含新增 2 例）
- [x] P2：SQL 规则层移植 + `vn_settlement` 结算下沉 + `vn_step_atomic` 改造 + DCL；云端 DDL/DCL 已执行并只读核验；本地 golden 59 例生成、严格 58/0 差异；**云端 59/59 对拍已执行签字（mode=read）**
- [x] P3：views/vn.js 前端接线 + 云 shim 5 端点（step 直调 RPC）+ 云包补资产 + vnDefs fail-fast
- [x] P4：全量回归（94/58/144/144/18）+ 红线扫描 PASS + 云 SQL 结构核验；云后端旧 VN 路由移出部署包，零 SQLite 守卫 2/2 转绿
- [x] 更新地图 + 执行记录 + 验收清单 + 经验/日志；**未归档**（真机未完成）
- [x] 云端 golden 59 例批量对拍（2026-12-08 主理人 `mode=read` 执行；batch 01/02 各 10/10 + 单条 c21–c59 39/39，共 59/59、0 失败、门控 58/58；`g12_gap_01` 观察项语义一致）→ 已回填 `VN_S9_ACCEPTANCE.md` §2/§5 与 `VN_CLOUD_SQL_EXEC.md`
- [x] 2026-12-09 VN 增量同步到旧包 + 覆盖发布（用户拍板「同步旧包·保链接」）：从 `deploy_workbuddy_cloud/frontend` 复制 12 个 VN 增量文件到 `deploy_workbuddy/frontend`（保留旧包 `cloud-config.js` 的 `/api/cloudrelay` endpoint 不动）；复制后两包仅 cloud-config.js 一处差异；旧包前端测试 144/144；旧包后端 `vn.router` 残留为死代码（前端 shim 全拦截 VN 端点，不落 SQLite）；覆盖发布到原链接 `https://yaya-french.app.workbuddy.host/?sharecode=DDDL37CYWW`，verified=true。中途误用 `language:python + startCmd:python serve.py` 发布失败（容器缺依赖/端口未起），已立即用 static 参数恢复发布、链接可用。
- [x] 真机 8 项闭环（2026-12-09 AI 浏览器会话：登录/刷新稳定、start→step→state、幂等重放、XP 零写入、结果卡片全命中；4.3/4.5/4.7 因缺第二邮箱与临界存档标 `[~]`）+ 归档 + Git 提交

## 验收标准

> `[x]` 真机验收通过 / `[~]` 开发完成或自测通过、待真机 / `[ ]` 未完成。真机未验不得勾 `[x]`。

- [~] `/api/chat` 响应含 user_turn_id，云版 cloudChat 同样回传；前端可组装 dialogue_turn_ids（本地 94 例全绿）
- [~] 云数据库 14 个新规则/结算函数建成，`vn_step_atomic` 替换完成；**golden 云端 59/59（门控 58/58）对拍已通过并签字**（本地 58/0 亦过）
- [~] `vn_step_atomic()` 内部按 auth.uid() 定 owner、GRANT authenticated（proacl 只读核验通过），客户端自报判定/owner 无效
- [~] `views/vn.js` 已接线 start→说法语→step→结果，幂等键/重放覆盖显示已实现；sw.js + entry.contract 基线同步（真机未验）
- [~] 云 shim 5 端点命中正确数据源（defs 静态 / start/reset/sim A-RPC / state RLS 直读 / step 直调 RPC）；云后端不再装配 VN 路由
- [~] 本地后端 94 例、双端 58 例、本地/云前端各 144 例、云后端 18 例、红线扫描 PASS；云 SQL 结构只读核验通过
- [x] 云端登录用户真机闭环（2026-12-09 AI 浏览器：收码→start 200→step 200 code=0→state 读回→同幂等键重放 replayed=true；零 xp_events 已验）—— 核心闭环通过
- [~] 跨 owner 隔离 + 同意双闸真机（缺第二受邀邮箱与临界存档，条件项不冒充）
- [x] 云端 golden 59 例批量对拍回填（6 批 SQL 已备；长批次 base64 转录损坏后拆短批次重跑，59/59 全等）

## 变更记录

- 2026-12-08 创建；用户确认方案B（判定下沉 SQL）+ turn id 一并修；三路成员只读分析（ENG/FE/QA）闭环后开工。
- 2026-12-08 架构收敛：用户拍板 step 走"纯 SQL 判定 + 前端直调 RPC"，作废 Bearer 透传；P2/P3/P4 已同步新口径。云端实测：PG17 正则 \m/\M、[[:<:]]、\d/\s/\w 映射全可用；dialogue_turns 有 owner_id DEFAULT auth.uid() 支持 SQL 内回表。
- 2026-12-08 收口：云端执行块 08–14（6 个新函数 + 替换 vn_step_atomic + DCL），pg_proc 只读核验 18 个 vn_* 函数与 step 的 owner+authenticated 权限；云后端旧 VN 路由移出部署包（本地逐字副本备份在 cache），零 SQLite 守卫 2/2 转绿；本地 94/58/144/144/18 与红线扫描全绿。云端 golden 批量对拍与真机 8 项因工具/登录条件未闭环，任务保持活动态。
- 2026-12-08 补记：云数据库工具恢复，主理人 `mode=read` 完成 golden 59 例对拍——batch 01/02 各 10/10，单条 c21–c59 39/39，合计 59/59 全等、0 失败、门控 58/58，`g12_gap_01` 观察项语义一致；长批次 base64 两次转录损坏（byte 13197/2936/2804）经脚本拆短批次规避，非 SQL 缺陷。已回填验收清单 §2/§5、执行记录。剩余唯一阻塞：真机 8 项待用户配合。
- 2026-12-09 真机前置：诊断发现线上旧包从无 VN 代码（含 VN 的 cloud 包未发布、域名 404）。用户拍板「同步旧包·保链接」。主理人只读比对两包差异（VN 全为增量、cloud-config.js 为唯一架构差异），备份 9 文件后精确复制 12 个 VN 文件到旧包、保留 cloud-config.js；确认 cloud_relay.py 对非 auth 路径透传 authorization（RPC owner 闸门不失效）、前端 apiRequest 先走 shim 拦截 VN 端点（后端 Python vn.router 为死代码不落 SQLite）；旧包前端测试 144/144。覆盖发布到原链接成功（verified=true）。中途一次 `language:python` 发布失败已用 static 参数恢复。经验：发布目录无 requirements.txt 时勿改 language，沿用已验证的 static 参数。剩余阻塞仍为真机 8 项。
- 2026-12-09 收口：AI 浏览器会话完成真机 8 项中的核心闭环（登录/刷新稳定、start/step/state、幂等、XP 零写入、结果卡片），并根治真机暴露的 5 项前端缺陷（详见 TASK-0121）；线上 v10 发布回归全绿。4.3/4.5/4.7（跨 owner、同意双闸、第二邮箱）因条件不足标 `[~]`。任务归档。
