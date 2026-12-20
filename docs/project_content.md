# 项目地图（project_content）

> **用途**：接到需求后先查本文件，定位改动点，再动手。
> **维护规则**：新增/删除/变更任何工具或目录后，必须同步更新本文件（见 AGENTS.md 硬性规则）。
> 最后更新：2026-12-14

## 地图维护原则（TASK-0025 起生效）

1. 本文件是**全局索引**：每个工具条目 ≤ 2 行（功能一句话 + 状态 + 详情指针），不承载详情。
2. 工具/产品的详情（功能说明、架构契约、QA 报告、使用说明）一律写在 `tools/<工具名>/` 的 README.md 或 docs/ 内，本文件只留指针。
3. 条目描述超过 2 行视为缺陷：先把多出的内容下沉到工具内部文档，再瘦身本文件。
4. 数据地图（`docs/data_content.md`）同理：说明列只记要点，口径/契约详情登记在工具内部文档。

## 目录结构

```
tool_box/
├── README.md                 # 项目总说明（人读）
├── AGENTS.md                 # AI 协作规范：任务工作流（模型读）
├── .gitignore
├── docs/
│   ├── project_content.md    # 本文件：项目地图
│   ├── data_content.md       # 数据地图
│   ├── git_guide.md          # Git 使用命令文档
│   ├── workflow-checklist.md # 开工前/上云前/发布前自检清单（O1–O6，TASK-0144）
│   ├── night_ops.md          # 夜班章程（23:00-09:00 无人值守自动迭代，TASK-0028）
│   ├── night_ops_user_guide.md  # 夜班使用说明（人读，快速开始/常见问题）
│   ├── lessons.md            # 经验库：跨项目通用经验
│   ├── workbuddy_mvp_design.md          # WorkBuddy MVP 设计文档
│   ├── workbuddy_multi_account_analysis.md  # WorkBuddy 多账号分析
│   └── multi_account_tools_analysis.md      # 多账号工具调研
├── tasks/
│   ├── task_state.md         # 任务看板（活动任务索引 + 归档记录）
│   ├── next_id.txt           # 任务编号单一计数器（领号取当前值并 +1 写回）
│   ├── _TEMPLATE.md          # 任务文件模板（验收三态 + 状态取值）
│   ├── night_backlog.md      # 夜班任务池（每晚巡库刷新）
│   ├── night_reports/        # 夜报目录（每晚收口产物）
│   ├── active/               # 进行中的任务文件
│   └── archive/              # 已完成任务归档（按 YYYY-MM 分目录）
├── tools/
│   ├── xhs_crawler/          # 小红书博文爬取（详见下方工具索引）
│   ├── annual_report_reader/ # 行业龙头年报带读（详见下方工具索引）
│   ├── service_manager/      # 服务管理工具（详见下方工具索引）
│   ├── french-learner/       # 呀呀法语：Web 法语学习产品（独立 Git 仓库）
│   ├── workbuddy-multi-account/  # WorkBuddy 多账号管理（详见下方工具索引）
│   ├── pdf-translate-service/ # PDF论文翻译售卖服务（混合引擎+公网交付，详见工具索引）
│   └── _template/            # 新工具脚手架（README + main.py）
├── shared/                   # 跨工具公共代码
└── data/
    ├── input/                # 输入数据（入 git）
    ├── output/               # 工具产出（不入 git）
    └── cache/                # 缓存（不入 git）
```

## 目录职责

| 目录 | 职责 | 说明 |
|------|------|------|
| `docs/` | 项目文档、地图与经验库 | 地图是需求的定位入口，必须与实际同步 |
| `tasks/active/` | 进行中的任务文件 | 一任务一文件，从 `_TEMPLATE.md` 复制 |
| `tasks/archive/` | 已完成任务归档 | 按 `YYYY-MM/` 分目录存放 |
| `tools/<工具名>/` | 每个小工具的全部代码 | 互相独立，可单独运行 |
| `tools/_template/` | 新工具脚手架 | 复制后改造，不要直接在模板里开发 |
| `shared/` | 跨工具公共代码 | 只放被 ≥2 个工具使用的代码 |
| `data/` | 全局数据 | 三个子目录职责见数据地图 |

## 工具索引

| 工具 | 路径 | 入口 | 功能一句话 | 状态 | 详情 |
|------|------|------|-----------|------|------|
| xhs_crawler | tools/xhs_crawler/ | server.py（Web）/ main.py（CLI） | Python 爬取指定博主、指定时间范围内的小红书博文，本地 Web 界面 + CLI | 待真机验收 | tools/xhs_crawler/README.md |
| annual_report_reader | tools/annual_report_reader/ | server.py（Web，:5001）/ main.py（CLI）/ h1_2026.html（单页分析台） | 行业龙头年报带读（申万一级 31 行业龙头，GLM 或 --local 零 GLM 本地模式，记忆增量续跑）；扩展「2026 A股半年报分析台」六板块单页 + v1.1 引导 + v1.2 视图化 + v1.3 公司抽屉 + v2.0 概念卡(SM-2) + v2.1 故事带读问答 + v2.2 行业地图 + v3.0 每日任务/成长雷达 | 31行业带读29家（TASK-0046）；半年报分析台已发布；v1.1/1.2/1.3（TASK-0086/88/89）、v2.0/2.1/2.2（TASK-0091/93/92）、v3.0（TASK-0098）完成 | README.md；半年报详见 h1_2026_docs/USER_GUIDE.md；路线看板 MASTER_PLAN.md；评测 PRODUCT_REVIEW_AND_ROADMAP.md |
| service_manager | tools/service_manager/ | server.py（Web，:5002） | Python 启动、重启、关闭服务，查看服务状态与日志 | 待真机验收 | tools/service_manager/README.md |
| french-learner | tools/french-learner/ | start.bat 一键启动（后端 :8000 被占自动回退 8001-8019 + 本地语音 :8011；可离线直开 frontend/index.html） | 呀呀法语：Web 法语学习产品（重述式 AI 口语陪练 + i+1 分级输入 + CEFR 定级 + 生词卡 SM-2 复习 + 读音规则 + 发音教练 + 听力磨耳 + 每日路径/XP + DELF/TCF 冲刺 + 面客建设里程图 + 留存激励 + 使用反馈收集）；独立 Git 仓库 | 阶段 0-4 及读音/成长/成就/留存反馈均已验收；Wave 0-2 已合并点亮：v2.2 零基础 A1 / v2.3 内容工厂（106 篇+音频 1072 变体）/ v3.2 发音教练 / v3.0 每日路径+XP / v3.1 听力磨耳；v3.3 语法微卡待集成（TASK-0078）；留学剧情模式 Étrangère 设计冻结（TASK-0109）；P3 架构评审门 CONCERNS（TASK-0111：4 ADR + B0–B6）；4 项设计层缺陷已裁定修复（TASK-0112：B0 id 错配 + consent patterns + 音译 + ⑧ flag）；P4 核心地基完成（TASK-0113：契约定稿 + speech_act 双胞胎规则层 + golden 58 例 + 两 JSON，双端/全量回归全绿）；P4 服务端权威完成（TASK-0114：vn_step_atomic RPC 三副本同源 + QA 全绿）；VN 云端 SQL 已落地（TASK-0115：两表/RLS/4 RPC 执行 20 条 + 结构核验）；S9 判定下沉 SQL + 前端直调 RPC 完成（TASK-0116：14 个新函数/替换 step/DCL 已上云并只读核验，云后端旧 VN 路由移出部署包，本地 94+58+144+144+18 与红线全绿，云端 golden 59/59 对拍已签字；2026-12-09 AI 浏览器真机闭环 start/step/state/幂等通过，5 项前端缺陷根治并上线 v10，TASK-0115/0116/0121 收口归档；VN P5 七角色 15 组台词 + 前端呈现完成 TASK-0122（Inès 按用户 2026-12-09 新口径补写）；P7 语义判定正式接入 TASK-0125 已上云切 enforce，TASK-0133 真机 `verdict=FULL` 打满；0132/0125/0131/0126 已归档，4.5 双闸真机 UI 留 `[~]`；TASK-0134/0135/0136 已归档（E2E 持久化 session 零验证码、修 step_no 类型 bug 剧情可连续推进 step 6），4.5 consent 闸门好感度未升 L3 仍 `[~]`；TASK-0137/0138/0139 已归档（health 抖动可恢复+在线语义收敛不依赖云版空壳 /api/*、云端 global_forbidden 34→权威 4 条根治 doctor 幕 41005，二次发布 v20/?v=15 真机通过）；TASK-0148 剧情模式沉浸舞台壳开发+自测通过（全屏舞台+沉浸/完整双态，云契约与其余 11 功能不动，风格中立后置待用户拍板，真机未做） | tools/french-learner/README.md（总纲/认领看板见 docs/MASTER_PLAN.md；管线契约 docs/PIPELINE.md；架构见 ARCHITECTURE*.md；剧情模式见 docs/VN_*.md；**建设里程图=docs/VN_BUILD_ROADMAP.md**；新会话入口=docs/VN_HANDOFF.md 交接卡；P3 评审=docs/VN_ARCH_REVIEW.md；P4 契约=docs/VN_P4_CONTRACT.md；云 SQL 执行记录=docs/VN_CLOUD_SQL_EXEC.md） |
| workbuddy-multi-account | tools/workbuddy-multi-account/ | server.py（FastAPI，bind-first 自定端口，专属段 8010-8029，事实文件 data/cache/workbuddy-multi-account/port.json）/ start_second_instance.bat（双开第二窗口）/ Web 面板双开开关 + 同步任务按钮 | WorkBuddy 多账号管理：多账号登录、自动签到、聊天记录合并与迁移、切号任务快照迁移、账号删除、双开不同账号、两账号共享任务列表，Web 管理面板 | 进行中（凭据助手 5.12+ TASK-0104；端口根治 TASK-0052；切号写锁 TASK-0107；迁移共享可见 TASK-0152；双开脚本 TASK-0153 真机机制过；Web 双开开关 TASK-0154；两账号共享任务列表 TASK-0156 单测 78/78 绿，真机两窗口侧栏一致性待窗口；5.13.1 凭据路径迁移根治切号失效 TASK-0158；签到谎报成功与幂等判定/refresh uid 校验根治 TASK-0159；失效注册表代理致网络不可达根治 TASK-0160） | tools/workbuddy-multi-account/README.md |
| pdf-translate-service | tools/pdf-translate-service/ | web/index.html（交付网站，mock/local/cloud 三模式）/ server.py（FastAPI 翻译服务+根路由托管前端，:7860/:8000）/ engine.py（混合引擎+本地mock引擎）/ postprocess.py（图区域原文覆盖 + CMap异体字归一化）/ glossary_clean.py（BabelDOC 原始术语表清洗→交付用中英术语对照表） | PDF 论文英译中售卖服务：下单→上传→自动翻译→看进度→下载；引擎可配（TRANSLATE_ENGINE，线上 modelscope=Qwen/Qwen3.5-27B 免费官方API，代码默认 Bing 免key，可选 siliconflow 官方需 key）；保真后处理（图内文字不翻译+异体字归一化，默认开）；0成本公网：WorkBuddy 引导页 + ModelScope 创空间前后端同源 | 已上线（TASK-0102；2026-11-23 修复 ConnectTimeout 切 Bing + 两项保真后处理线上验证；2026-11-24 切 ModelScope API-Inference，2页论文136段约10分钟出片，图内英文保留/异体字0/术语原样） | tools/pdf-translate-service/README.md |
| xianyu-bot | tools/xianyu-bot/ | bot.py（goofish-cli WebSocket 消息流）/ webui.py + web/index.html（本地 Web 控制台 :8765）/ bot_dom_legacy.py（旧 DOM 版备份）/ config.json / replies.json / start.bat / start_webui.bat | 闲鱼客服自动回复：按关键词回复定价、扫描件不支持、交付时间、进度、交付文件等；不自动收文件/上传/回传；支持 dry_run、45s 冷却、每会话 3 次上限、断线重连、本地控制台看状态/日志/改配置/启停 | goofish-cli 0.6.6 已扫码登录；Web 控制台接口与页面验证通过；当前 dry_run=true，收到消息只记录不发送；低内存机器需 NODE_OPTIONS 限制 Node 堆 | tools/xianyu-bot/README.md |
| game-video-kit | tools/game-video-kit/ | main.py（CLI：persona/topics/script/subtitle/highlights/titles/export/pipeline/serve） | 情侣游戏视频 AI 内容工具箱：人设卡 + 30 条选题 → 脚本初稿（LLM 可插拔/本地兜底）+ 本地 Whisper 字幕 + 高光切片清单 + 双平台标题标签 + 发布清单；serve 为手机录屏 WiFi 上传一键流水线 | 自测通过（本地兜底全链路 + 高光合并复测 + serve HTTP 上传实测），真机待用户录一期视频 | tools/game-video-kit/README.md；起步配置见 setup_guide.md |
| ai-event-dashboard | 工作区外独立仓库 `D:/WorkBuddy/2026-12-13-23-21-42/AI比赛报名看板.html` | 单文件 HTML（内联 CSS/JS，双击即开） | 赛寻赛事决策看板：83 场赛事多维筛选/成本收益评分/主办方分类 + 为你精选悬停详情浮层（可点击官网链接）+ 数据来源对比 + 启元星工作台（四模块 + 6 节点进度/结果闭环 + 本机持久化），调研→报名→设计→开发→提交→结果闭环 | 产品完工、真机验收通过（TASK-0155 建仓/TASK-0161 结果闭环/TASK-0162 精选悬停浮层），线上已重发至 12-15 版（12-16 起改动仅本地，未重发） | 数据内联在 HTML 常量；进度存浏览器 localStorage |

## 常见需求 → 改动点定位

| 需求类型 | 去哪里改 | 需要同步更新 |
|----------|----------|--------------|
| 新增一个小工具 | 复制 `tools/_template/` → `tools/<工具名>/` | 本文件工具索引、`data_content.md` |
| 修改某工具逻辑 | `tools/<工具名>/` | 工具 README（详情写工具内部文档） |
| 工具新增功能/特性 | 工具代码 + 工具内 README/docs | 本文件索引行（一行内更新状态） |
| 修改工具的输入/输出 | 工具目录 + `data/` 下对应文件 | `data_content.md` |
| 抽取/新增公共函数 | `shared/` | 本文件目录职责（如有新目录） |
| 调整 AI 工作流/规范 | `AGENTS.md` | 无 |
| 开工自检 / 复盘优化 | `docs/workflow-checklist.md`（三段清单） | `AGENTS.md` 指针、`docs/lessons.md` |
| 呀呀法语上云/发布前核对 | `tools/french-learner/docs/CLOUD_CONTRACT.md` + `scripts/preflight_check.py` | 改 rpcCall 时同步契约表 |
| 呀呀法语美术/生图提示词 | `tools/french-learner/docs/art-style-research/`（style-research.md + PROMPT_ENGINEERING_SPEC.md + GITHUB_IMAGE_SKILL_AUDIT.md） | 提示词规范 v1.1 是 Skill 唯一事实源；改风格注册表/锚点须同步 SPEC |
| ├ 5 风格对比产物（TASK-0147） | `docs/art-style-research/comparison/`（ui/index.html + ui-style-{A..E}.html + DECISION_LOG + GENERATION_LOG）+ `prompts/`（10 组提示词） | 0 credits 产物已交付；生图须逐批确认 credits，见 GENERATION_LOG 授权门 |
| ├ 对话页布局对比（TASK-0149） | `tools/french-learner/docs/art-style-research/comparison/chat-layout/`（index + layout-A 基线/B 沉浸/C 折中） | 静态对比产物；用户拍板 B 后已由 TASK-0150 实施上线 |
| ├ 对话页沉浸舞台（TASK-0150） | `deploy_workbuddy/frontend/`（index.html `#viewChat` + styles.css :1680+ + js/main.js :339-396 + sw.js v23）+ 外层镜像 | B 方案已上线：法语大字（桌面32/手机23.4px）+ 场景/生词抽屉 + 沉浸/完整双态；回归测试 `frontend/tests/chat_immersive_layout.test.mjs` 9/9；云契约零改动；线上四层特征核验过 |
| 云端缺表补齐脚本（TASK-0149/0140） | `tools/french-learner/docs/generated/cloud_missing_tables_8.sql` + `cloud_missing_tables_functions.sql` | 后者=6表4函数（0140）；前者=8表22策略（0149）；上云核验见当日日志 |
| 新增/调整呀呀法语生图 Skill | `tools/french-learner/.workbuddy/skills/yaya-vn-prompt-forge/`（13 文件） | 不入 git（.gitignore:50）；授权门写死 SKILL.md；风格常量引用 SPEC §2.2 不自建副本 |
| 检查/重建 Python 环境 | `tools/check_env.bat`（只读自检 + 打印重建命令）；项目 venv 在 `data/cache/toolbox-venv/` | 无（venv 不入 git） |
| 夜班自动化调整（NightOps） | `docs/night_ops.md`（夜间 agent 无权修改章程，须用户白天确认） | 无 |
| 更新文档/地图 | `docs/` | 结构变更必须同步地图 |
| 任务管理 | `tasks/task_state.md` + `tasks/active/` | 完成后归档 |
| 沉淀/查阅通用经验 | `docs/lessons.md` | 收录标准见该文件头 |

## 新工具接入流程

1. 复制 `tools/_template/` 为 `tools/<工具名>/`（小写英文 + 连字符命名）
2. 填写工具 `README.md`（用途、用法、输入输出、依赖）
3. 实现逻辑，数据读写遵循 `data/` 目录约定（见数据地图）
4. 更新本文件"工具索引"（一行索引，详情写进工具 README）+ `docs/data_content.md` 数据登记
5. 按 AGENTS.md 工作流登记任务，完成后提交 git
