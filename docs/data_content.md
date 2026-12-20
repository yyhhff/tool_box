# 数据地图（data_content）

> **用途**：查"数据从哪来、到哪去、什么格式"。
> **维护规则**：任何工具新增/变更输入输出文件后，必须同步登记本文件（见 AGENTS.md 硬性规则）。
> 最后更新：2026-12-14

## 数据目录约定

| 目录 | 用途 | 是否入 git |
|------|------|-----------|
| `data/input/` | 各工具的输入数据（小型样例数据建议入库，便于复现） | 是 |
| `data/output/` | 工具产出的结果文件 | 否（.gitignore） |
| `data/cache/` | 临时缓存，可随时删除，不影响正确性 | 否（.gitignore） |
| `tools/<工具名>/` | 工具自身代码与 README（不放数据） | 是 |

**文件命名规范**：`<工具名>_<内容>.<扩展名>`，如 `pdf_merge_input_list.txt`。

**登记原则**（TASK-0025 起生效）：说明列只记"生产者→消费者 + 要点"；数据口径、契约、安全红线等详情写在对应工具内部文档（说明列给指针），本表不承载长说明。

## 数据文件登记表

### xhs_crawler

| 数据/文件 | 路径 | 格式 | 生产者 | 消费者 | 说明 |
|-----------|------|------|--------|--------|------|
| 小红书登录态 | data/cache/xhs_state.json | JSON（浏览器 storage_state） | xhs_crawler：扫码确认登录或 Cookie 导入后保存 | xhs_crawler | 失效时重新扫码/导入；不入 git |
| 博文归档结果 | data/output/xhs_crawler/<博主ID>_<start>_<end>/ | JSON/CSV/MD + images/ | xhs_crawler | 人 | 不入 git；notes.md 可直接阅读 |
| 抓取运行日志 | data/output/xhs_crawler/<博主ID>_<start>_<end>/run.log | 文本（追加式） | xhs_crawler | 人 | 事后排查风控/失败用；不入 git |

### annual_report_reader

| 数据/文件 | 路径 | 格式 | 生产者 | 消费者 | 说明 |
|-----------|------|------|--------|--------|------|
| 年报带读用户配置 | data/input/annual_report_reader/config.json | JSON（top_n、行业筛选、overrides、last_run） | annual_report_reader：Web/CLI 自动保存；可手工编辑 | annual_report_reader | 入 git；"记忆"载体之一，记录上次运行范围 |
| 年报带读分析索引 | data/output/annual_report_reader/index.json | JSON（每公司：行业/年份/状态/报告路径/时间） | annual_report_reader | annual_report_reader（增量跳过依据）+ 人 | 不入 git；"记忆"载体之二 |
| 单公司带读报告 | data/output/annual_report_reader/companies/<代码>_<年份>/report.md | Markdown | annual_report_reader（GLM 或 --local 本地程序生成） | 人 / Web 报告阅读 | 不入 git；财务数字提取自年报原文并标页码；本地模式报告标注「未调用大模型」 |
| 跨行业龙头横向对比 | data/output/annual_report_reader/industries/<年份>_31行业龙头横向对比.md | Markdown | analyzer_local（--local 模式生成） | 人 / Web 报告阅读 | 不入 git；29 家龙头营收/净利/同比/ROE/现金流对比，数字来自 extractor |
| 行业对比报告 | data/output/annual_report_reader/industries/<行业>_<年份>.md | Markdown | annual_report_reader（≥2 家完成后生成） | 人 / Web 报告阅读 | 不入 git |
| 原始年报 PDF | data/output/annual_report_reader/pdfs/<代码>_<年份>.pdf | PDF | fetcher：巨潮资讯网下载 | extractor | 不入 git；长期保留，已存在则复用，可手动放入兜底（TASK-0012 起改此路径） |
| 行业快照 | data/cache/annual_report_reader/industry_snapshot.json | JSON（31 行业 × 市值前 8 候选） | industry.py：申万成分（akshare）+ 腾讯行情 | industry.select / Web | 不入 git；接口失效时选股回退此快照 |
| 巨潮 orgId 映射 | data/cache/annual_report_reader/orgids.json | JSON（代码 → orgId） | fetcher：巨潮 topSearch | fetcher | 不入 git；缓存避免重复查询 |
| 半年报分析台六张数据表 | data/output/h1_2026/h1_2026_{market,chain_link,double_growth,chain_company,watch,macro}.csv | CSV（UTF-8 BOM） | data-engineer：真实检索 + 授权数据回填 | 资料库 database 节点 + 单页 HTML | 不入 git；行数与表头/口径见 h1_2026_docs/CONTRACT.md |
| 半年报分析台快照 | data/output/h1_2026/SNAPSHOT_DATA.json | JSON（六键对象数组） | data-engineer：与六 CSV 同步生成 | h1_2026.html 内嵌离线快照 | 不入 git；SDK 不可用时兜底渲染 |
| 半年报 NeoData 直连指标缓存 | data/output/h1_2026/h1_2026_neodata_p1.json | JSON（104 codes 原始指标，含 _meta 头） | data-engineer：NeoData 直连抓取 | 六 CSV 回填与锚点审计 | 不入 git；与六 CSV 同目录（2026-11-21 夜班巡库补登） |
| 半年报分析台单页 | tools/annual_report_reader/h1_2026.html | HTML（单文件全内联） | frontend-dev + 总指挥回填数据/DB ID | 资料库 page `yW9mpdOLsoy5AlL7dUALWI` + 发布页 | 入 git；资源零外链、数据全内嵌、含免责声明；使用说明见 h1_2026_docs/USER_GUIDE.md |
| 半年报分析台文档集 | tools/annual_report_reader/h1_2026_docs/（CONTRACT/DATA_FINANCE/DATA_MACRO/QA_REPORT/USER_GUIDE/GAP_ANALYSIS/REALTIME_AND_COST.md） | Markdown | pm / 数据研究员 / QA / 架构师 / 产品文档 | 全角色 + 人 | 入 git；数据契约与口径、35 条验收、对标差距、实时化与成本方案，详情见各文件 |
| 版本路线看板 | tools/annual_report_reader/MASTER_PLAN.md | Markdown | 产品（评测后立项） | 全角色 + 人 | 入 git；v1.0–v4.0 版本总表、波次依赖、认领看板、诚实边界；产品内 #roadmap-card 为其可见投影（TASK-0086） |
| 产品评测报告 | tools/annual_report_reader/PRODUCT_REVIEW_AND_ROADMAP.md | Markdown | 产品评测 | 人 | 入 git；六维评分 + 与呀呀法语对比 + 版本路线来源；MASTER_PLAN 的输入 |
| v1.1 定级档案（浏览器） | localStorage `arr_beginner_profile` | JSON（mode/score/level/date） | h1_2026.html obSet() | h1_2026.html obGet() | 不入 repo；存于用户本机浏览器，无账号不上传；mode=beginner（新手模式，含定级分档）/ full（跳过引导）；TASK-0086 |
| v1.2 视图偏好（浏览器） | localStorage `arr_view_state` | JSON（mode/active/kpi/filter） | h1_2026.html viewSave() | h1_2026.html viewGet() | 不入 repo；存于用户本机浏览器；mode=tab（单板块）/ pano（全景全展开），active=当前板块 key，kpi/filter=是否展开；TASK-0088 |
| v2.0 概念卡复习进度（浏览器） | localStorage `arr_concept_srs` | JSON（cardId → {repetitions,ease_factor,interval_days,due}） | h1_2026.html ConceptSystem.save() | h1_2026.html ConceptSystem.get() | 不入 repo；本机浏览器；SM-2 移植 srs.py，四档评分，due=YYYY-MM-DD；22 张概念卡（含 PE/PB）；TASK-0091/0098 |
| v2.2 行业 checklist（浏览器） | localStorage `arr_industry_checklist` | JSON（chain → [bool×6]） | h1_2026.html IndustryMap ckSave() | h1_2026.html IndustryMap ckGet() | 不入 repo；本机浏览器；3 条产业链各自 6 步勾选状态；TASK-0092 |
| v3.0 每日学习闭环（浏览器） | localStorage `arr_daily_state` | JSON（date/streak/xp/days/done/counts/badges/seen） | h1_2026.html DailySystem save() | h1_2026.html DailySystem get() | 不入 repo；本机浏览器，无账号不上传；只追踪学习习惯不追踪投资收益；断签只重置 streak，XP/成就不清零；TASK-0098 |

### service_manager

| 数据/文件 | 路径 | 格式 | 生产者 | 消费者 | 说明 |
|-----------|------|------|--------|--------|------|
| 服务状态记录 | data/cache/service_manager/services.json | JSON | service_manager：Web 界面操作后保存 | service_manager | 不入 git（被 .gitignore 的 data/cache/ 覆盖，2026-11-19 演练勘误）；记录各服务运行状态与进程ID |
| 服务日志 | data/cache/service_manager/logs/<service_id>.log | 文本（追加式） | 各工具 server.py 输出 | service_manager：日志查看 | 不入 git；排查服务问题用 |

### french-learner（独立 Git 仓库；详情见其 README.md 与 docs/）

| 数据/文件 | 路径 | 格式 | 生产者 | 消费者 | 说明 |
|-----------|------|------|--------|--------|------|
| 呀呀法语对话脚本（历史原型） | tools/french-learner/demo.html（内嵌 SCENARIOS） | JS 对象 | 内置于 Demo | demo.html 前端交互 | 入 git；历史单文件原型，保留供对照 |
| 呀呀法语应用数据库 | tools/french-learner/backend/data/yaya.db | SQLite（多表：核心 9 + 输入流/画像/成就/反馈/XP 今日任务/听力记录等增量表） | backend/seed.py 首次启动灌入；seed_input.py 同步语料；app.py 运行时读写 | backend/app.py API | 不入 git；删库重启自动重建种子数据；表结构见其 docs/ARCHITECTURE*.md。成就落 achievements（TASK-0058）；反馈落 feedback（TASK-0062）；XP 落 xp_events/daily_tasks（TASK-0079）；精听记录落 listening_logs、画像走 skill_events('listening') 懒计算（TASK-0071） |
| 呀呀法语架构与章程 | tools/french-learner/docs/ | Markdown（架构契约、章程、QA 报告等） | 架构师 / PM / 测试 | 前后端开发、独立验收 | 入 git；契约 v1/v2、定级/考级契约与安全红线、QA 报告，详情见各文件 |
| 呀呀法语云端调用契约 | tools/french-learner/docs/CLOUD_CONTRACT.md | Markdown（9 个 RPC 的参数/返回/依赖表/核对状态） | TASK-0144（按前端调用点核对） | 上云前逐项核对 + `scripts/preflight_check.py` 门禁 | 入 git；生产应用固定为 `wbapp_EJ9n73H0NPfXIMXefG2J9F`；改 rpcCall 必须同步本表 |
| 呀呀法语分级语料 | tools/french-learner/data/input/texts.json | JSON（106 篇：A1=44/A2=21/B1=21/B2=20，含逐句 audio_url） | 内容角色原创编写 + v2.3 内容工厂 AI 生成经审校入库 | seed_input.py 启动加载入 input_* 三表 | 入 git；原创教学示例，CEFR 为教学标注；A1 十篇为 v2.2 零基础批次（TASK-0065），gen_* 均为内容工厂产出（AI 审校留审计，TASK-0066/0069，批次 1 达成）；改动需重启服务同步 |
| 呀呀法语定级题库 | tools/french-learner/data/input/assessment_questions.json | JSON（v2，24 题四档 A1/A2/B1/B2 各 6，每档词汇/语法/理解各 2） | 内容角色原创编写 | backend/assessment.py 启动加载、进程内缓存 | 入 git；原创教学示例非官方真题；answer_idx/explanation_zh 仅服务端判分用，GET 零下发；权重 0/1/2/3、加权满分 36、保底 A1（TASK-0065）；详见其 docs/ARCHITECTURE_PLACEMENT.md；改动需重启服务同步 |
| 呀呀法语考级模拟卷 | tools/french-learner/data/input/exam_papers.json | JSON（2 套原创卷 delf_b2_01/tcf_b2_01，每套 8 题） | 内容角色原创编写 | backend/exam.py 启动加载、进程内缓存 | 入 git；原创模拟非官方真题；四类敏感字段 GET 白名单投影零下发、重复交卷不幂等；详见其 docs/ARCHITECTURE_EXAM.md；改动需重启服务同步 |
| 呀呀法语发音教练难点句库 | tools/french-learner/data/input/pron_coach_focus.json | JSON（100 句，5 标签 y_vs_u/nasal/r/elision/liaison） | 内容角色原创编写 | backend/pron_coach.py 选句器加载、进程内缓存 | 入 git；v3.2 发音教练难点句，每句 fr/cn/cefr/tags/focus_word；三池选句器另一池复用 texts.json 逐句、词卡池复用 word_cards；改动需重启服务同步（TASK-0067） |
| 呀呀法语语法微卡库 | tools/french-learner/data/input/grammar_cards.json | JSON（50 张原创卡：10 类错误标签 × A1-B2 分层，每卡 title/summary_zh/例句/patterns） | 内容角色原创编写（TASK-0078） | backend/grammar.py 启动加载、进程内缓存 | 入 git；patterns 是"提示性入口"非语法判定；阅读 chip/复习 banner/对话第 3 次推卡三嵌入消费；改动需重启服务同步（TASK-0078） |
| 呀呀法语读音规则库 | tools/french-learner/data/input/pronunciation_rules.json | JSON（读音规则 patterns，v1.1 后未动） | 内容角色原创编写（TASK-0027 读音覆盖修复） | backend/pronunciation.py INPUT_FILE 启动加载 | 入 git；读音规则与覆盖 97.8% 的数据底座；改动需重启服务同步（2026-11-21 夜班巡库补登） |
| 呀呀法语内容工厂缓存 | tools/french-learner/data/cache/content_pipeline/（demand_queue / candidates / validation_reports / review_audit.jsonl / audio/ 含 <seq>_v1 男声与 <seq>_v2 缩略形真实语速变体） | JSON + JSONL + MP3 | content_pipeline CLI（demand/gen/validate/review/audio/audio-variants） | review_store 审校入库 + content_review/listen router 取音 | 不入 git；需求队列/候选/校验报告/审计日志/批量音频（标准 536 + 变体 1072，TASK-0071）；人审是入库唯一通道，AI 审校亦留审计；断点续跑；契约见其 docs/PIPELINE.md（TASK-0066/0071） |
| 呀呀法语 Whisper 模型缓存 | C:\Users\Karen\.cache\huggingface\hub\models--Systran--faster-whisper-tiny | 模型权重（~75MB） | faster-whisper 首次加载自动下载 | asr_service/server.py | 不入 git；已下载则离线可用；换模型改 YAYA_ASR_MODEL 环境变量；word_ts=1 词级时间戳见 TASK-0067 |
| 呀呀法语剧情模式设计文档 | tools/french-learner/docs/VN_{CONCEPT_GDD,VISUAL_BIBLE,ARCHITECTURE,DESIGN_DECISIONS}.md | Markdown ×4 | 多角色设计推演（TASK-0109）→ 主理人汇编 | 后续编码任务 + 人 | 入 git；概念/GDD/视觉/架构/决策记录；vn_events.json 已落地（TASK-0113），vn_runs/vn_trace 表本地三副本同源（TASK-0114）+ 云端已执行建表/RLS/4 RPC（TASK-0115，PG17）；执行记录见 tools/french-learner/docs/VN_CLOUD_SQL_EXEC.md |
| 呀呀法语剧情模式 P3 架构评审 | tools/french-learner/docs/VN_ARCH_REVIEW.md | Markdown | 4 成员并行评审（TASK-0111）→ 主理人汇编；TASK-0112 追加裁定注记 | 后续编码任务 + 人 | 入 git；CONCERNS 判定 + 4 条 ADR + B0–B6 + 三份一页纸；4 项设计层缺陷已于 TASK-0112 裁定修复（§6 各项修复结论 + ADR-003 决策 7/8 + §4.3 N 公式注记）；旧 id 仅作审计举证 |
| 呀呀法语剧情模式设计冻结修订裁定 | tools/french-learner/docs/VN_DESIGN_DECISIONS.md | Markdown | TASK-0112（用户裁定 4 项 + 工程/质量双校验）→ 主理人汇编 | 编码会话 A（vn_affinity.json 写入权已解除） | 入 git；§9 含四项裁定、B0 规范 id 映射表、写入权解除条件与 P4 开放项（yuna_sincere 白名单、[2,5] 区间语义）；与 GDD R1-E 修订块、HANDOFF §3 id 列同源 |
| 呀呀法语剧情模式 P4/P5 规则层与配置 | tools/french-learner/data/input/vn_{events,affinity}.json + tests/shared/vn_golden.json | JSON ×3（12 事件 + 7 角色规则 + 14 对象/58 门控例） | TASK-0113（ENG + QA golden）/ TASK-0122（P5 内容层） | speech_act.py / vn_engine.py + 双端互测 vn_dual_check.py + 前端 defs 投影 | 入 git；P5 起 `vn_events.json` 增 `character_lines`（7 角色 15 组，Inès 2 组按用户 2026-12-09 新口径：礼貌好奇可问、好感按写作原则不机械扣、头巾不作奖励；判定规则未动），`content_version=1.0.0-p5`；三副本逐字节同源，`deploy_workbuddy/data/input/` 补齐两份冻结源；判定字段零改动，契约见 docs/VN_P4_CONTRACT.md |
| 呀呀法语剧情模式 P4 服务端权威与云 | tools/french-learner/backend/routers/vn.py + backend/db.py（vn_runs/vn_trace）+ backend/tests/test_vn_{step_atomic,economy,redlines}.py | Python（三副本 vn.py sha256 同源 + 云 DDL/RLS/4 RPC SQL 落 CLOUD_MIGRATION_MAP §6） | TASK-0114（ENG 权威 RPC + QA 三套件 51 例，主理人 8 偏离裁定） | S9 前端接线（choice_id `{event_id}:continue` 经 defs 下发）+ 云控制台执行 §6 SQL | 入 git；vn_step_atomic 服务端权威（幂等/双版本/语言证据必填/零 xp_events）；TASK-0116 起云侧判定/结算下沉 SQL（`docs/VN_SQL_RULES_MIGRATION.md` 14 个新函数 + 替换 step + DCL 已上云核验），云部署包不再带 Python VN 路由，前端 `rpcCall('vn_step_atomic')` 直调；golden SQL/期望见 `docs/generated/vn_sql_rules_{golden.sql,expected.json}` |
| 呀呀法语剧情模式 P6 语义判定影子评测集 | tools/french-learner/data/input/vn_semantic_eval.json | JSON（≥40 条样本：text/character_id/event_id/expect_intent/expect_feel/expect_redline/expect_feel_direction） | TASK-0124 内容成员产出（按 `docs/VN_SEMANTIC_JUDGE_PLAN.md` §2 schema） | `scripts/vn_semantic_shadow.py` 离线跑批 + 对拍报告 | 入 git；覆盖 8 意图（礼貌好奇/恶意冒犯/脏话/头巾/网安攻击/服务稳定性/无关/其他）；expect_redline 仅硬边界为 true；零写入、不接主线判定、不改 content_version；报告出 `data/output/`（不入 git） |
| 呀呀法语剧情模式 P7 语义判定接入数据与脚本 | tools/french-learner/docs/generated/vn_semantic_sql_{patch.sql,expected.json} + deploy_workbuddy/frontend/js/vn_semantic.js | SQL 草稿 + JSON golden（21 例）+ ESM 纯函数 | TASK-0125 主理人接手产出（成员 502 失败零落盘；契约 `docs/VN_SEMANTIC_INTEGRATION_CONTRACT.md`） | `backend/tests/test_vn_semantic_settlement.py`（7 例模拟）+ 前端 `tests/vn_semantic.test.mjs`（19 例） | 入 git；2026-12-11 收口：SQL 22 函数已上云站点应用、`semantic_mode=enforce`、前端 `SEMANTIC_V2_ENABLED=true`；TASK-0133 给判定指定 `deepseek-v4.1-flash`（auto 25.7s 超时），真机 `148613` 验出 5 键 `verdict=FULL` 落库；±1 微调 + redline 41010；三处 prompt 逐字一致锁；被 serve 仅 frontend/，外层历史镜像已同步；TASK-0136 修 step_no 字符串→数字（云端 RPC 返字符串致剧情第2幕起 41001），缓存 v18/import v14；E2E 登录态持久化到 `~/.agent-browser/sessions/`（yaya-e2e --restore），email 绑定 localStorage，邀名增至 3 邮箱（+iayuhg@gmail.com）；TASK-0138 云端 `vn_frozen_cfg().global_forbidden` 从 34 条无差别并集对齐权威源 4 条（haha/je rigole/lol/mdr），其余 30 条均被各事件局部 forbidden 覆盖（上云脚本 `docs/generated/vn_frozen_cfg_align.sql`），根治跨幕误杀；TASK-0137/0139 前端在线语义收敛：health.js 有界重试+状态机+可清理 watch，setOnline/业务失败不再依赖云版空壳 /api/*（云版 /api/scenes 返 object、/api/profile 返 null），在线由 health+云闸门决定，缓存 v20/import v14/?v=15 |

### workbuddy-multi-account

| 数据/文件 | 路径 | 格式 | 生产者 | 消费者 | 说明 |
|-----------|------|------|--------|--------|------|
| WorkBuddy 多账号管理数据 | tools/workbuddy-multi-account/workbuddy.db | SQLite（accounts/chat_messages/checkin_records/settings 四表） | server.py：启动时自动初始化 | server.py + 前端 | 不入 git（.gitignore）；含测试/账号数据；结构定义在 models.py，删库后重启自动重建 |
| 客户端登录凭据（5.13.1+） | ~/.workbuddy/auth/workbuddy-desktop.info（旧版：%LOCALAPPDATA%\CodeBuddyExtension\Data\Public\auth\） | JSON（account.uid + 加密 accessToken envelope） | 客户端写；升级时复制旧文件并留 .info.migrated 标记 | workbuddy_client.find_auth_file / account_service.activate_account 读写 | **客户端私有数据，不在本仓库**；工具只服务主实例，双开隔离路径见下方 workbuddy-second-config 行（TASK-0158） |
| WorkBuddy 凭据快照 | tools/workbuddy-multi-account/credentials/<account_id>.info | JSON（客户端凭据原样复制，含 accessToken） | account_service.bind_account：添加账号时从客户端凭据文件复制 | workbuddy_client：构建 Bearer 请求 | 不入 git（.gitignore）；**含登录态 token，严禁入库**；失效后客户端重新登录并调 POST /api/accounts/{id}/refresh；DELETE 账号时同步删除（TASK-0045） |
| WorkBuddy 运行日志 | data/output/workbuddy-multi-account/*.log | 文本（追加式） | server.py 输出 | 人 | 不入 git；排查问题用 |
| 端口事实文件 | data/cache/workbuddy-multi-account/port.json | JSON（schema/service/port/pid/url/health/started_at） | server.py：bind+listen 成功后原子写，退出时按 pid 清理 | cleanup_old_service.ps1、open_browser.ps1 | 不入 git；端口唯一事实来源，浏览器必须校验 `/health` 的 service 字段后才打开；stale 文件一律拒绝（TASK-0052） |
| 客户端任务列表快照 | ~/.workbuddy/<uid>/sidebar-list-snapshot.json | JSON（version/savedAt/items[]，每项含 id/title/state/updatedAt/lastActivityAt/space） | WorkBuddy 客户端写；TASK-0037 切号时合入目标 uid | WorkBuddy 客户端 UI（侧边栏任务列表） | **客户端私有数据，不在本仓库**；uid 与工具账号映射见凭据快照 account.uid；写入须停机+备份+原子替换；详情见 tools/workbuddy-multi-account/README.md |
| 客户端会话记录库 | ~/.workbuddy/workbuddy.db（sessions 表，按 user_id 隔离） | SQLite | WorkBuddy 客户端写；TASK-0037 迁移时 UPDATE user_id | WorkBuddy 客户端 | **客户端私有数据，不在本仓库**；有 wal/shm，写入须停机+备份；串号防护靠 UPDATE ... WHERE user_id=源 AND id IN 任务集 |
| 任务快照迁移备份 | data/cache/workbuddy-multi-account/snapshots/<时间戳>/ | JSON + SQLite 副本 | task_snapshot_service 写前备份 | 迁移失败回滚 | 不入 git；写前备份 sidebar 快照与 workbuddy.db（含 wal/shm）|
| 双开第二实例配置目录 | data/cache/workbuddy-second-config/ | WorkBuddy configDir（内含 auth/*.info + workbuddy.db + app/ userData） | start_second_instance.bat 或 Web 面板双开开关（TASK-0154）设 WORKBUDDY_CONFIG_DIR 后由客户端自建 | 第二窗口客户端；session_sync_service（TASK-0156 同步 local 会话） | 不入 git；与主账号 ~/.workbuddy 完全隔离，登录另一账号（TASK-0153）；Web 开关启停不误杀主窗口（TASK-0154）；删目录即下线第二实例 |
| 会话同步写前备份 | data/cache/workbuddy-multi-account/session-sync-backups/<时间戳>/ | 两侧 workbuddy.db + wal/shm 副本 | session_sync_service 双向写前自动备份（TASK-0156） | 同步失败回滚 | 不入 git；每次同步给主/第二 db 各留一份时间戳目录，只备份 local 会话写入前的状态 |

### night_ops（夜班自动化，TASK-0028）

| 数据/文件 | 路径 | 格式 | 生产者 | 消费者 | 说明 |
|-----------|------|------|--------|--------|------|
| 夜班任务池 | tasks/night_backlog.md | Markdown（表格） | 夜班总指挥：每晚巡库全量刷新；白天用户可手工添加 | 夜班总指挥 | 入 git；条目须带白名单来源（文档路径）；章程见 docs/night_ops.md |
| 夜报 | tasks/night_reports/YYYY-MM-DD.md | Markdown | 夜班总指挥：09:00 收口时生成 | 人 | 入 git；演练文件加 -drill 后缀 |

### pdf-translate-service

| 数据/文件 | 路径 | 格式 | 生产者 | 消费者 | 说明 |
|-----------|------|------|--------|--------|------|
| 上传的 PDF | data/cache/pdf-translate-uploads/<uuid>.pdf | PDF | server.py：买家上传（随机名，不信任客户端文件名） | engine.py 翻译 | 不入 git；单文件 ≤50MB |
| 译文产物 | data/output/pdf-translate-tasks/<task_id>/<base>.zh-CN.{mono,dual}.pdf | PDF | engine.py：pdf2zh-next 混合引擎 | server.py 下载接口 → 买家 | 不入 git；mono 纯中文 / dual 双语对照 |
| 术语对照表 | data/output/pdf-translate-tasks/<task_id>/*.zh-CN.glossary.csv | CSV(utf-8-sig 带 BOM，2 列，利 Excel) | BabelDOC 自动提取 → glossary_clean.py 清洗 | 买家下载 | 不入 git；中英术语对照、机器抽取供参考；清洗规则见 data/output/pdf-translate-xianyu-listing/术语表清洗规则.md |
| 禁译术语表 | tools/pdf-translate-service/config/no_translate_glossary.csv | CSV(source,target,tgt_lng) | 人工维护 | engine.py（hyperscan 强制匹配） | 入 git；锁公式/图表标注/缩写不译，target 填原文 |
| 强化 system prompt | tools/pdf-translate-service/config/system_prompt.txt | 文本 | 人工维护 | engine.py → LLM | 入 git；约束只翻正文 |
| 任务状态/订单计数 | server.py 进程内字典（生产应落云数据库） | 内存 dict | server.py | 网站轮询 | 不落盘；生产须迁移云数据库持久化 |
| 创空间后端部署包 | data/output/pdf-translate-modelscope-space/ | 代码+web/ | 部署脚本复制 / HubApi.upload_file | ModelScope 创空间 | 含 web/ 同源前端；Docker :7860；个人 token 不入库；线上 engine=modelscope/model=Qwen/Qwen3.5-27B |
| WorkBuddy 引导页 | data/output/pdf-translate-workbuddy-demo/index.html | 静态 HTML | 人工编写 | WorkBuddy sites 发布 | 跳转到创空间服务页，避免裸域名 403 |
| 创空间部署结果 | data/output/pdf-translate-modelscope-deploy-result.json | JSON | deploy_modelscope_studio.py / 手工更新 | 运维核对 | 记录地址、验证状态、架构说明、ModelScope 引擎上线记录 |
| 翻译质量对比报告 | data/output/translate_compare/{对比报告,三方对比报告}.html | HTML+截图 | 人工实测 | 人（选型决策） | 不入 git；双工具/三方对比，含原文与各大版本页面截图 |
| 闲鱼上架素材 | data/output/pdf-translate-xianyu-listing/ | Markdown+PNG | 人工编写 / make_xianyu_assets.py | 闲鱼上架、人工接单 | 商品文案、前期 1 元/篇定价、接单 SOP、话术模板、主图与详情图 |
| 闲鱼机器人方案对比 | data/output/xianyu-bot-方案对比.md | Markdown | GitHub API 实测 + 人工评分 | 机器人选型 | 6 个项目硬指标、消息通道、凭据安全、License、迁移建议（选定 goofish-cli） |
| 机器人离线冒烟测试 | data/cache/test_xianyu_bot_v2.py | Python | 人工编写 | 迁移验收 | 验证关键词命中、冷却、去重、self/read/图片事件过滤、watch_once 事件循环；不连接闲鱼 |

### game-video-kit

| 数据/文件 | 路径 | 格式 | 生产者 | 消费者 | 说明 |
|-----------|------|------|--------|--------|------|
| 主播人设卡 | data/input/game_video_kit/persona.json | JSON（性格/口头禅/红线/情侣互动规则/平台备注） | 人工维护 | script_factory / titles / export | 入 git；"人设"唯一来源，改后脚本与标题随之变；LLM prompt seed 在此 |
| 选题库 | data/input/game_video_kit/topics.json | JSON（30 条：三款游戏各 10，含 hook/conflict/twist/platform） | 人工维护 | 各 CLI 命令按 ID 查 | 入 git；ID 形如 J-01/S-01/H-01 |
| 手机上传的录屏 | data/input/game_video_kit/uploads/ | 音视频（serve 命令接收，uuid 前缀防重名） | serve 网页上传 | pipeline（serve 自动触发） | 不入 git；仅白名单扩展名，分块写盘 |
| 脚本/字幕/高光/标题/发布清单 | data/output/game_video_kit/\<选题ID\>/ | MD + JSON + SRT/VTT | 各 CLI 命令 | 人（录制与发布） | 不入 git；发布清单含合规终审清单，人工确认后才发 |
| LLM 与 Whisper 配置 | tools/game-video-kit/config.json | JSON（LLM base_url/model、Whisper model、高光关键词） | 人工维护 | common.py / subtitle.py / highlights.py | 入 git；无 key 时脚本/标题走本地模板并明确标注"未调用大模型"；环境变量优先 |

### ai-event-dashboard（工作区外独立仓库）

| 数据/文件 | 路径 | 格式 | 生产者 | 消费者 | 说明 |
|-----------|------|------|--------|--------|------|
| 赛事/评分/来源/工作台数据 | `D:/WorkBuddy/2026-12-13-23-21-42/AI比赛报名看板.html` | 内联 JS 常量（DATA/DETAIL/SCORE/WORKSPACE/SOURCES） | 定期调研 + 人工维护（每周一 09:00 automation 刷新） | 看板渲染 | 入独立 git 仓库；无外部数据文件，改数据即改 HTML |
| 工作台进度/作品/草稿 | 浏览器 localStorage `workbench:contest-1:*` | JSON（本机、不区分账号） | 用户在看板工作台填写 | 看板工作台回显 | 不入 git；换设备/清缓存即丢失，界面已明示 |
| 赛事结果 + 迁移标记 | `workbench:contest-1:result` / `seed1246` / 全局 `workbench:schemaVersion`(='2') | JSON + 裸字符串标记 | 用户公示后录入结果（获奖/未获奖 TASK-0161）；系统写 seed 标记 | 结果节点/作品卡结果行/顶部状态三处联动 | 不入 git；result={award,prize,date,note,resultWorkId:'mine_1246'}；seed1246='1' 保证种子作品删除后不复现；schema v1→v2 迁移只补 result pending 不覆盖用户进度 |

## 数据流示意

```
data/input/ ────> tools/<工具> ────> data/output/
                        │
                        └──────────> data/cache/（临时，可删）
```

## 登记示例（虚构，供参考格式）

| 数据/文件 | 路径 | 格式 | 生产者 | 消费者 | 说明 |
|-----------|------|------|--------|--------|------|
| 待合并文件清单 | data/input/pdf_merge_list.txt | txt（每行一个路径） | 人工准备 | pdf_merge | UTF-8 |
| 合并结果 | data/output/merged.pdf | PDF | pdf_merge | 人 | 每次运行覆盖 |
