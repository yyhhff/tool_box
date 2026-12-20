# 任务看板（task_state）

> 当前所有活动任务的索引与状态。详细的需求分析和子任务清单在各任务文件中。
> **规则**：新任务 → 在 `tasks/active/` 建任务文件并登记到下方（**必填"项目"列**：工具名，跨项目改动填"tool_box 全局"）；完成 → 文件移入 `tasks/archive/YYYY-MM/`，下方移到归档记录。

## 活动任务

| ID | 项目 | 任务 | 优先级 | 状态 | 任务文件 |
|----|------|------|--------|------|----------|
| TASK-0157 | workbuddy-multi-account | 双开增强：修复会话归属污染（同步不再置空 user_id + 回滚 15 条）+ 凭据注入免扫码双开（面板按钮+API，快照注入第二实例 auth）。实测主 849f/第二 3773 已不同号，需求达成；写回改原地覆盖写+truncate+独占探测重试，加幂等短路；90/90 单测 + 真机 API no_change 验证通过 | 高 | 已完成（真机侧栏待用户目视） | tasks/active/TASK-0157-dual-instance-credential-inject.md |
| TASK-0149 | french-learner | 云端补齐 8 表根治首页缺表报错 + 对话练习页可见区域布局对比方案 | 高 | 云端线开发完成✅/自测通过✅/真机⏳（8表+索引+RLS+种子全核验+烟测清零；真机缺表报错消失待登录态验证）；对话页 3 方案对比已交付✅待用户拍板实施 | tasks/active/TASK-0149-cloud-missing-tables-chat-layout.md |
| TASK-0147 | french-learner | 五风格前端界面 + Chloé 角色图横向对比：10 组提示词(0 credits)+5 风格 html 对比界面+授权门留痕；生图须逐批确认 credits | 高 | 进行中（用户确认进入 5 风格对比阶段，方案沿用 SPEC v1.1） | tasks/active/TASK-0147-five-style-ui-char-comparison.md |
| TASK-0145 | french-learner | 剧情模式 1 屏视觉样稿：赛璐璐角色 + 水彩背景（纯 SVG 自绘，不生图），先出样稿供拍板再批量接入 | 高 | 进行中（用户跳过提问，按报告推荐方向自行拍板） | tasks/active/TASK-0145-vn-visual-sample.md |
| TASK-0142 | french-learner | 剧情角色美术风格调研：5 风格报告 + 15 张公开样图已下载嵌入报告，待用户拍板 | 中 | 进行中（13/15 样图到位；D3/E2 Wikimedia 源站不可达待补） | tasks/active/TASK-0142-art-style-research.md |
| TASK-0122 | french-learner | Étrangère VN P5：七角色专属台词 + 前端呈现，守 Inès 敏感性红线；三副本同源 + golden 回归 | 高 | 进行中（P5 已上线核验全绿；匿名闸门 4.7 第一组真机 PASS；4.3/4.5/4.7 因 OTP 会话失效 + 429 限流挂起，用户决定之后再做） | tasks/active/TASK-0122-vn-p5-character-content.md |
| TASK-0120 | french-learner | OTP 登录链路状态机化：验码态持久化 + 限流 retry_after 可观测 + 发码防抖 + 契约/E2E；AI 浏览器真机收码登录 + 刷新两次稳定通过 | 高 | 已完成（真机通过，随 TASK-0119 链路一并签收） | tasks/active/TASK-0120-yaya-otp-state-machine.md |
| TASK-0002 | xhs_crawler | 小红书博文爬取工具 | 中 | 进行中（待真机验收） | tasks/active/TASK-0002-xhs-crawler.md |
| TASK-0005 | xhs_crawler | 小红书爬虫 Web 前端 + 依赖安装 | 中 | 进行中（代码完成，待验收） | tasks/active/TASK-0005-web-ui.md |
| TASK-0006 | xhs_crawler | 反爬加固 + 登录增强（Cookie 导入/风控即停） | 高 | 进行中（代码完成，待验收） | tasks/active/TASK-0006-anti-crawl-login.md |
| TASK-0007 | xhs_crawler | 修复假登录误判 + 保留 xsec_token + 异常落日志 | 高 | 进行中（代码完成，待验收） | tasks/active/TASK-0007-fix-false-login.md |
| TASK-0024 | workbuddy-multi-account | WorkBuddy 多账号管理工具（MVP） | 高 | 进行中（真机验收核心链路通过：加密凭据解密 + bind 快照 + 真实签到 +100 积分到账确认；缺陷 D1-D10 已修复并 git 提交 b224775/73a86a6；遗留聊天记录 API 探索、第二账号 bind、前端） | tasks/active/TASK-0024-workbuddy-multi-account.md |
| TASK-0029 | french-learner | 逐词点击学发音 + 连读教学（例句/短语） | 中 | 进行中（浏览器真机验收三步全过：token→单词卡/连读卡/零回归，待验收） | tasks/active/TASK-0029-linking-teaching.md |
| TASK-0032 | french-learner | 读音学习交互重构：贴词气泡 + 连读内嵌（取代模态跳转） | 高 | 进行中（浏览器真机四步全过：气泡原地/外点关闭/再点收起/内嵌展开收起/完整讲解回位，待用户验收） | tasks/active/TASK-0032-pron-inline-popover.md |
| TASK-0098 | annual_report_reader | v3.0 每天十分钟（今日任务 + XP/连续天数/成就 + 六维成长雷达 + 断签不惩罚） | 高 | 进行中 | tasks/active/TASK-0098-v30-daily-ten-minutes.md |
| TASK-0102 | xiaoxiang-deals | 小象超市省钱菜谱推荐工具（本机采集+常驻后端+内网穿透，手机实时访问） | 中 | 阻塞（子任务1 结论：Web 端无商城，待用户定替代数据源） | tasks/active/TASK-0102-xiaoxiang-deals.md |
| TASK-0078 | french-learner | Wave 2 车道 B：v3.3 语法微卡（50 显性语法卡 + 阅读 chip/复习 banner/对话第 3 次推卡三嵌入） | 高 | 已完成（已归档：用户真机验收确认 + 集成点亮 2026-11-21） | tasks/archive/2026-11/TASK-0078-v3.3-grammar-cards.md |
| TASK-0103 | game-video-kit | 情侣游戏视频 AI 内容工具箱（真声皮套 + 抖音/B站双发） | 中 | 进行中（开发完成+自测通过：本地兜底30选题×3命令90次全过、高光合并逻辑复测通过；A4真实Whisper转写+A10真机待用户录一期） | tasks/active/TASK-0103-game-video-kit.md |
| TASK-0106 | french-learner | 呀呀法语全量部署（WorkBuddy 云服务版：邮箱白名单 + 24表上云 + 免密钥 LLM + 同应用语音） | 高 | 进行中（已上线待真机验收：旧链接已覆盖为全量版，开发+自测完成，登录/AI/数据/语音真机待用户验；登录跨域故障转 TASK-0108） | tasks/active/TASK-0106-french-cloud-full-deploy.md |
| TASK-0108 | french-learner | 呀呀法语登录修复：旧应用同域云服务重建（B 方案） | 高 | 进行中（待开通旧应用云服务） | tasks/active/TASK-0108-yaya-legacy-cloud-fix.md |

## 归档记录

> **编号说明**：TASK-0051、TASK-0052、TASK-0056 各有两条不同项目的记录（并发领号重号遗留）。为免破坏文档与经验库引用，不重命名；新任务一律走 `tasks/next_id.txt` 单一计数器。**注意：计数器的"读号→用号→写回"非原子，并行会话同时领号仍会重号（TASK-0056 于 2026-11-20 复发）；根治需加文件锁或由协调方统一发号。**

| ID | 项目 | 任务 | 完成日期 | 归档位置 |
|----|------|------|----------|----------|
| TASK-0162 | ai-event-dashboard | 为你精选卡片悬停详情浮层：3 张 .tp 卡 hover/focus/触屏弹出可点击详情卡（名称/奖金/截止/精选理由/成本资源要求/官网跳转链接），独立 #tpHover 浮层+安全区+定位翻转+键盘触屏+keepHover 互斥+render 重建关闭；UI 专家团三阶段 + 真机验收 8 项全过；本地提交 921c9e6，线上未重发 | 2026-12-20 | tasks/archive/2026-12/TASK-0162-contest-hovercard.md |
| TASK-0161 | ai-event-dashboard | 启元星赛事工作台结果闭环：进度 5→6 节点加"待公示"琥珀态、作品 1246 录入（我的作品+官方状态徽标）、结果抽屉双入口（获奖绿 done/未获奖中性 skipped 文案覆写）、localStorage v1→v2 迁移不覆盖用户状态 + seed1246 标记防重复；WORKSPACE 846 人/评审中；UI 专家团三阶段 + 浏览器真机双路径验收通过；本地提交 27362e0，线上未重发 | 2026-12-20 | tasks/archive/2026-12/TASK-0161-contest-result-loop.md |
| TASK-0160 | workbuddy-multi-account | 修复签到「网络不可达」：注册表残留失效代理 127.0.0.1:7877 被 urllib 默认读取 → ConnectionRefused → 静默 CODE_NO_NETWORK；`_request` 改显式 opener 只认 `getproxies_environment()`，无则直连并忽略注册表代理，异常落日志；3 新测 + 全套 115/115 绿；用户重开 bat 后真机两账号 status=online、my-work 真签到 +100（2700→2800、4 条记录、连续 28 天） | 2026-12-18 | tasks/archive/2026-12/TASK-0160-checkin-dead-registry-proxy.md |
| TASK-0159 | workbuddy-multi-account | 修复签到谎报成功：API 按 daily_checkin.success 返回 422 + 真实原因，is_already_checked_in 带 HTTP code（401/网络错误不算幂等）、前端与定时日志按真实结果、refresh uid 校验防刷错账号；14 新测 + 全套 112/112 绿；真机 my-second 刷新快照后 +100 到账（2400→2500，5 条记录），my-work 如实报 401/UID_MISMATCH，8010 新代码重启；定时日志真机触发待 9:00 | 2026-12-15 | tasks/archive/2026-12/TASK-0159-checkin-false-success.md |
| TASK-0158 | workbuddy-multi-account | 修复 5.13.1 凭据路径迁移导致切号失效 / SAME_ACCOUNT：find_auth_file 改 configDir/auth 新布局优先 + 迁移标记禁用旧路径兜底，default_auth_file 固定 home 基准防双开 env 劫持，前端幂等态不报红；8 新测 + 全套 98/98 绿，8010 新代码重启，客户端未动；真机切号留用户 | 2026-12-14 | tasks/archive/2026-12/TASK-0158-auth-path-513-migration.md |
| TASK-0156 | workbuddy-multi-account | 双开两账号共享任务列表：主/第二 db 的 local sessions 双向同步（user_id='' 共享可见、幂等 UPSERT + 写前备份 + 30s 后台节流），面板「同步任务」按钮 + start 自动同步 + sync-tasks API；6 新测 + 全套 78/78 绿；真机两窗口侧栏一致性待用户窗口，验收 5 留 `[ ]` | 2026-12-14 | tasks/archive/2026-12/TASK-0156-shared-session-sync.md |
| TASK-0155 | ai-event-dashboard | 赛寻赛事决策看板：调研→报名→设计→开发→提交闭环（65 场赛事筛选/评分/来源对比 + 启元星工作台四模块 + 本机进度持久化）；产品完工、浏览器真机验收通过，本任务补台账 + 建独立 Git 仓库 + 归档 + 线上重发（12-15 切账号后成功，链接不变 verified）；入口页接入访问统计 | 2026-12-15 | tasks/archive/2026-12/TASK-0155-ai-event-dashboard.md |
| TASK-0154 | workbuddy-multi-account | Web 面板顶部常驻「双开第二实例」开关：一键启停隔离窗口（后端内置 13 项脏 env 清洗 + 进程特征匹配不误杀主窗口），3 API + 16 单测全绿 + 全套 72/72；真机点开关待用户窗口，验收 5 留 `[ ]` | 2026-12-14 | tasks/archive/2026-12/TASK-0154-second-instance-toggle.md |
| TASK-0153 | workbuddy-multi-account | 双开 WorkBuddy 不同账号同时在线：start_second_instance.bat（独立 configDir + 自动定位 5.13.1 真二进制 + 清洗继承 MCP/IPC/session env + --dry-run 只读自检）；README v1.8.0 + 两地图同步；真机双开待用户窗口，验收 5 留 `[ ]` | 2026-12-14 | tasks/archive/2026-12/TASK-0153-workbuddy-dual-instance.md |
| TASK-0148 | french-learner | 剧情模式沉浸舞台壳：从通用外壳抽离为全屏舞台 + 沉浸/完整双态，云契约/业务函数/state/其余11视图零改动；风格中立后置。回归 20/20 + 门禁 33/33 + preflight PASS；线上真机（OTP 持久化 session）核验舞台DOM/双态切换/连续两幕 step_no 数字/5键 verdict/离页复位全绿；SW v22/?v=17；手机视口真机未复测沿用本地 harness | 2026-12-13 | tasks/archive/2026-12/TASK-0148-vn-immersive-stage.md |
| TASK-0152 | workbuddy-multi-account | 切号迁移改为共享可见（user_id='' 全局可见，两账号都能看到同一批任务；56/56 单测+服务重启通过，真机切号待用户窗口） | 2026-12-14 | tasks/archive/2026-12/TASK-0152-shared-visible-migration.md |
| TASK-0151 | french-learner | vn_semantic 2 处单测漂移修复：改测试对齐生产权威（线上 SEMANTIC_V2_ENABLED=true + deepseek-v4.1-flash + 云端 enforce），不改源码；全量 254/254、preflight PASS、版本未升未发布 | 2026-12-12 | tasks/archive/2026-12/TASK-0151-vn-semantic-test-drift.md |
| TASK-0150 | french-learner | 对话页沉浸布局方案 B 实施+发布：法语大字（桌面32/手机23.4px）、场景/生词抽屉、沉浸/完整双态；SW v23、新增回归测试 9/9、preflight PASS；线上四层特征核验通过 | 2026-12-12 | tasks/archive/2026-12/TASK-0150-chat-immersive-layout-B.md |
| TASK-0146 | french-learner | 生图提示词规范与 Skill 前期准备：GitHub 14 仓库审计（自建为主+2蓝本）+ 提示词规范 v1.1（5风格锚点/角色图/负向词/SOP）+ 项目级 Skill yaya-vn-prompt-forge（13文件，授权门写死，6验收点全过） | 2026-12-11 | tasks/archive/2026-12/TASK-0146-prompt-skill-prep.md |
| TASK-0144 | tool_box 全局 | 复盘 O1–O6 机制化：开工前清单 + 云端契约表（9 RPC）+ 发布前门禁脚本（正/反向自测通过）+ lessons 合并 + 两地图索引 | 2026-12-11 | tasks/archive/2026-12/TASK-0144-workflow-retro-optimization.md |
| TASK-0143 | french-learner | 全量语料上云：发布账号 106篇/536行/686词，与本地权威源字段级 md5 全一致；清理 s10 转录污染（6多余词+2音标）与 6条 word_count 漂移 | 2026-12-11 | tasks/archive/2026-12/TASK-0143-cloud-corpus-full-migration.md |
| TASK-0141 | french-learner | 剧情模式提为第一卖点：桌面首 tab+高亮、移动底栏首位、首屏引导；双副本4文件 md5 一致 + sw v21/?v=16 + 单测 19/19；发布 verified + 线上特征串全命中 + 真机 DOM 验收（tabVn 首位 featured / 底栏首位 / banner 可见 / 切换渲染 viewVn 正常） | 2026-12-11 | tasks/archive/2026-12/TASK-0141-vn-primary-entry.md |
| TASK-0140 | french-learner | 补齐云端缺失表(4)+函数(4)：根治手机端 could not found the table/function 报错；6表+10RLS+16索引+4函数参数核验一致；灌 8篇语料(8/48/60)；函数级烟测(模拟uid)+真机 rpc_smoke_e2e.sh 四RPC全PASS；烟测数据清零、既有表数据完好；灌入手法突破=parameters 直传结构化数组免 base64 损坏 | 2026-12-11 | tasks/archive/2026-12/TASK-0140-cloud-missing-functions.md |
| TASK-0139 | french-learner | 真机二次修正在线语义：setOnline 不依赖云版空壳 /api/*（改 mergeOnlineData 纯函数+直接回在线），main.js 去 goOffline、chat/review 4 处业务失败去 setOffline；sw v20/?v=15；health 单测 19/19（+2 真机回归契约），二次发布线上核验全绿；真机 setOffline→setOnline 闭环通过（SW cache-first 需新 SW 激活后再 reload 一次） | 2026-12-11 | tasks/archive/2026-12/TASK-0139-health-online-semantics.md |
| TASK-0138 | french-learner | 修 doctor_headache 41005：云端 global_forbidden 34 条无差别并集对齐权威源 4 条（haha/je rigole/lol/mdr），安全性验证 30 条全被局部覆盖零遗漏；明文 sql 上云重定义+核验 4 条+云端 vn_speech_act_match design 句 passed:true；golden 58/58 PASS；完整 UI 剧情到 doctor 幕标 `[~]` | 2026-12-11 | tasks/archive/2026-12/TASK-0138-global-forbidden-align.md |
| TASK-0137 | french-learner | 修 health 抖动误切离线：health.js 有界重试(3次)+连续失败状态机+可清理 watch(20s轮询/visibilitychange)，main.js 云闸门后单例探测+setOnline；单测 17/17+全量 221/223；sw v19/?v=14 发布真机发现 setOnline 架构假设错，由 TASK-0139 根治；状态机页内实测全过 | 2026-12-11 | tasks/archive/2026-12/TASK-0137-health-recovery.md |
| TASK-0136 | french-learner | 修 VN step_no 字符串/数字类型不匹配（云端返字符串致前端 typeof 判定失败、页面 step_no 恒 0、剧情第2幕起 41001、只能推进一幕）：normalizeStepNo 纯函数 + 6 例单测（端到端验证 p_step_no 1→2）；缓存 v18 + import v14 + 双副本 md5 + 重发布线上核验；真机剧情连续推进到 step 6 验证修复；4.5 consent 闸门未自然触发保留 [~] | 2026-12-11 | tasks/archive/2026-12/TASK-0136-vn-stepno-type-fix.md |
| TASK-0135 | french-learner | 根治 E2E 反复烧验证码：agent-browser 持久化 session（yaya-e2e --restore）+ otp_resilient 三命令 + check 体检 + verify 补写 email 绑定（修漏绑定坑）；gmail 加邀请名单（未收到码改 QQ）；验码 133682 后重建 daemon + reload 登录态仍有效（check=OK），根治验证通过、后续剧情零验证码 | 2026-12-11 | tasks/archive/2026-12/TASK-0135-e2e-session-persist.md |
| TASK-0134 | french-learner | 4.5 同意双闸真机 UI 补验：多轮尝试（重复 open / 同页 replace / email 绑定 / 持久 session / 分步 eval），真实 UI 链路打通但 consent 闸门（好感度升 L3=9分）未自然触发 + daemon 超时干扰，按 runbook 保留 [~]；衍生 TASK-0135/0136 两项根治 | 2026-12-11 | tasks/archive/2026-12/TASK-0134-consent-gate-ui-realdevice.md |
| TASK-0133 | french-learner | 语义判定指定快速模型：根治 auto 模型 25.7s 超时导致 verdict=NULL（deepseek-v4.1-flash 1.0s 返回合法 5 键），llmText 支持模型偏好 + 缓存 v17 + 双副本同步；200 例单测 198 通过（2 例既有基线失败）；同链接重发布并线上核验 v13/v17；真机 `148613` 验出 verdict=FULL（verify/step code=0/enforce/trace 5 键落库），TASK-0125 核心目标打满 | 2026-12-11 | tasks/archive/2026-12/TASK-0133-semantic-fast-model.md |
| TASK-0132 | french-learner | 修复 cloud.js llmText() 误把 models.list() 裸数组解构成 {data}，恢复 chat/翻译/VN 语义判定 LLM 链路；解包修复 + 契约单测 + 双副本 + 发布上线；真机 verdict FULL 由 TASK-0133 接力签收（chat/翻译单独 UI 抽查留 `[~]` 可选） | 2026-12-11 | tasks/archive/2026-12/TASK-0132-llm-models-list-unpack.md |
| TASK-0125 | french-learner | Étrangère VN P7 语义判定正式接入：B 服务端权威微调 + 脏话按角色/情境 + 合规变体；SQL 22 函数上云指纹对齐、enforce 已切；TASK-0129 真机闭环 + TASK-0133 真机 5 键 verdict=FULL 落库，核心目标打满 | 2026-12-11 | tasks/archive/2026-12/TASK-0125-vn-semantic-integration.md |
| TASK-0131 | french-learner | VN S9 真机补验：4.3 跨 owner 读隔离/写 41008、4.7 匿名 42501 与 B 自身 step code=0 全部真机 PASS；4.5 同意双闸仅受控 state（非真机 UI）保留 `[~]` 遗留项随档归档 | 2026-12-11 | tasks/archive/2026-12/TASK-0131-yaya-s9-gates-realdevice.md |
| TASK-0126 | french-learner | 修复 cloud_relay 丢 prefer 头导致 `.insert().select()` 拿不到新行 id；TASK-0128 真机回读 id=2 端到端签收，原 RR-1 频控/daemon 坑由抗重启 OTP 脚本根治 | 2026-12-11 | tasks/archive/2026-12/TASK-0126-relay-prefer-forward.md |
| TASK-0130 | french-learner | VN verdict 真值补验与验收脚本去放水：真机定位 verdict=null 真因=平台侧 LLM 无可用模型（diag ms=408/llm_err=暂时没有可用的模型，非超时/parse/evidence）；修脚本判定去放水（verdict FULL/PARTIAL/NULL 显式档+5 键校验）+ 凭证落点根治（用户主目录双写回退，抗环境清 cache）；端到端重跑 exit 0 闭环 PASS（verify/turn/start/step code=0/enforce/trace step_no=1），verdict 真值受平台阻塞标 `[~]` | 2026-12-10 | tasks/archive/2026-12/TASK-0130-vn-verdict-realvalue.md |
| TASK-0129 | french-learner | Étrangère VN P7 enforce 态真机闭环补验（TASK-0125 遗留）：根治两坑（凭证目录被环境清空→落根 data/cache；verify 会话在 SDK 单例内存→合并 verify+VN 到单次 eval 避免二次 open 丢失），新建 vn_enforce_full_e2e.sh；真机跑通 verify=OK + start + golden 法语轮(id=8) + vn_step_atomic code=0/semantic_mode=enforce + vn_trace 落库 step_no=1；修脚本判定 bug（转义 JSON grep 假阴性→node 解析）；LLM verdict 降级 null 未覆盖 5 键落库标 `[~]` | 2026-12-10 | tasks/archive/2026-12/TASK-0129-vn-enforce-realdevice.md |
| TASK-0128 | french-learner | yaya 收口：独立仓 Git 清理推送（54 提交+工作区分 5 主题，78MB 陈旧副本/内部配置/yaya.db 挡在 ignore 外）+ OTP 真机补验闭环：诊断并修复 verify EMPTY 根因（缺 isExistingUser 选择 signIn/signUp），从 sessionStorage 恢复凭证后 verify=OK/insert=OK/回读 id=2，TASK-0126 RR-1 真机闭环；脚本增强（429 retry_after 解析、v.error 打印、失败保留凭证）；enforce 态 VN UI 闭环列为可选后续 | 2026-12-10 | tasks/archive/2026-12/TASK-0128-yaya-git-closeout-and-realdevice.md |
| TASK-0127 | french-learner | 应用归属统一到单账号（方案A）：站点应用 EJ9n73… 云服务 ACTIVE + 同域 relay；云库按实际架构最小重建（invited_emails/RLS/is_invited/2 邮箱 + LLM + dialogue_turns 探针表），不建用不到的 24 表；cloud-config 换公钥、SW v14、两副本一致、relay 单测 16/16；发布上线 health=1.0.0/链接不变/新公钥上线；真机 OTP 登录+云写入回读 id=1（prefer 头透传）+LLM 路径 login_required 全通过；修 otp_resilient.sh Windows MSYS 路径 bug。旧应用删除待用户控制台手动（工具无删应用能力） | 2026-12-10 | tasks/archive/2026-12/TASK-0127-yaya-single-account.md |
| TASK-0124 | french-learner | Étrangère VN P6 语义判定影子模式：48 条冻结评测集（8 意图/Inès 新口径/硬边界）+ 契约 schema + 离线跑批脚本（mock/cloud provider、schema 校验/降级/缓存/预算/零写入）+ 13 例测试；实跑纠偏 C 降为信息维度、门槛收敛 A(100%)+B(≥0.80)；golden 58/58 + 配置契约 19/19 + SQL 哈希 LOCKED；mock 桩 verdict=维持 SQL（非真实 LLM 结论），真实对拍待云凭证；本期离线不真机不发布 | 2026-12-09 | tasks/archive/2026-12/TASK-0124-vn-semantic-shadow.md |
| TASK-0123 | french-learner | 前端「更多 → 路线图」接入 Étrangère 剧情线（最终 1 可玩 + 3 规划；用户反馈后去掉内部地基与章节式命名/误导计数；后端常量唯一维护点 → 静态投影 → 前端分区；修复生成器丢 vnDefs 与 `__all__` 漏导出致 /api/roadmap 500；Node 180/180、Python 32/32；线上 v11 全绿、真机目视+刷新验收通过） | 2026-12-09 | tasks/archive/2026-12/TASK-0123-vn-roadmap-customer-facing.md |
| TASK-0116 | french-learner | Étrangère VN S9 前端接线 + 云 shim 改造（方案B：判定下沉 SQL；P1 turn id / P2 SQL 规则层+结算下沉 / P3 前端直调 RPC / P4 验收云端 golden 59/59 对拍签字；2026-12-09 AI 浏览器真机 start/step/state 闭环 + 幂等 + XP 零写入通过并根治 5 项前端缺陷，线上 v10 回归全绿；4.3/4.5/4.7 缺第二邮箱与临界存档标 `[~]`） | 2026-12-09 | tasks/archive/2026-12/TASK-0116-vn-s9-cloud-shim.md |
| TASK-0115 | french-learner | Étrangère VN 云端 SQL 落地 + 存档闭环（20 条 SQL 全成功 + 本地 54 例全绿 + 结构核验；2026-12-09 AI 浏览器真机存档闭环 start→step→state 读回 + 幂等重放通过） | 2026-12-09 | tasks/archive/2026-12/TASK-0115-vn-cloud-sql-exec.md（执行记录 docs/VN_CLOUD_SQL_EXEC.md） |
| TASK-0121 | french-learner | VN S9 AI 浏览器真机 + 五项前端缺陷根治：登录/刷新稳定 + start/step/state 闭环 + 幂等重放；BOOL 转 0/1、步号+1、event 取 pattern_id、SDK count 兼容、首登补档 + window.state 挂载；Node 180/180、Python 28/28；线上 SW v10 八项修复特征全命中、health 完整模式、首页/login 200，链接不变 verified=true（4.3/4.5/4.7 条件不足标 `[~]`） | 2026-12-09 | tasks/archive/2026-12/TASK-0121-vn-s9-browser-realdevice-fixes.md（Runbook tools/french-learner/docs/VN_S9_MANUAL_RUNBOOK.md） |
| TASK-0119 | french-learner | 转发层鉴权头串号根治：前端 `x-yaya-cloud-token` 承载 SDK 票据 + 后端隔离网关注入 Authorization；SW v7→v8 与 `?v=8` 根治旧 JS 缓存；Node 170/170×2、Python 23/23、线上黑盒 H-01~H-08 通过，真机 M-01~M-03 用户签收通过，门控 PASS | 2026-12-09 | tasks/archive/2026-12/TASK-0119-yaya-relay-auth-header.md（验证文档 tools/french-learner/docs/TASK-0119_RELAY_AUTH_VERIFY.md v1.3） |
| TASK-0118 | french-learner | 登录 invalid_grant 根治：验码成功直接复用 SDK session、boot 清残留旧会话；双镜像 165/165（后续基线 170/170）、线上回归通过，真机 M-01~M-03 用户签收通过，门控 PASS | 2026-12-09 | tasks/archive/2026-12/TASK-0118-yaya-refresh-invalid-grant.md（验证文档 tools/french-learner/docs/TASK-0118_INVALID_GRANT_VERIFY.md v1.2） |
| TASK-0117 | french-learner | 修复「名单邮箱被拒」误判（终态：pending.email + yaya_cloud_email 缓存；云端 is_invited 实测 true）+ OTP 防爆破服务端加固；真机 M-01/V-04 签收通过，门控 CONCERNS（M-02 未受邀邮箱真实收信未单独执行，服务端同构已验） | 2026-12-09 | tasks/archive/2026-12/TASK-0117-yaya-invite-whitelist-otp-guard.md（验证文档 tools/french-learner/docs/TASK-0117_VERIFY.md v1.2） |
| TASK-0114 | french-learner | Étrangère P4 服务端权威主线（S6-S8+S11）：本地 vn_step_atomic 权威 RPC + 云两表/RLS/4 RPC SQL（只落文档未实跑）+ 三副本 vn.py sha256 同源 + XP 零 xp_events；8 项偏离裁定 + 41007 矛盾裁定（开放项 D2）；五套 VN 92/92 + 后端全量 616/616 + golden 58/58 全绿；真机待云部署 | 2026-12-08 | tasks/archive/2026-12/TASK-0114-vn-p4-server-authority.md（新增 8 文件，改 db.py/app.py + 两 CLOUD_MIGRATION_MAP） |
| TASK-0113 | french-learner | Étrangère P4 核心地基：vn_step_atomic 契约定稿 + speech_act 规则层（Python/JS 双胞胎）+ golden N=14/58 例 + 两份 JSON；4 契约缺口全闭（含撇号假阴性红线漏洞根因修复）；双端 58/58 + 后端 38/38 + 前端 144/144 + 后端全量 562/562 全绿；真机待 P5 上层接线 | 2026-12-08 | tasks/archive/2026-12/TASK-0113-vn-p4-core-foundation.md（新增 12 文件，零设计层/三副本改动） |
| TASK-0112 | french-learner | Étrangère 设计冻结修订：4 项缺陷裁定修复（B0 id 错配 + consent 双闸 patterns + 音译 + ⑧ missing_doc flag）；3 成员回传 + 主理人单点落盘，6 项验收全过；B0 关闭、vn_affinity.json 写入权解除，留 2 项 P4 开放项 | 2026-12-08 | tasks/archive/2026-12/TASK-0112-vn-design-freeze-fix.md（改 GDD/HANDOFF/DECISIONS/ARCH_REVIEW 四文档） |
| TASK-0111 | french-learner | Étrangère P3 架构评审门（lean 档）：CONCERNS 判定 + 4 ADR + B0–B6 阻塞项 + 可访问性/音频/测试策略三份一页纸（4 项设计层缺陷已由 TASK-0112 裁定修复） | 2026-12-08 | tasks/archive/2026-12/TASK-0111-vn-p3-arch-gate.md（产出 docs/VN_ARCH_REVIEW.md） |
| TASK-0110 | french-learner | 留学剧情模式新会话交接卡 VN_HANDOFF（多会话文件所有权 + 冻结事实快照） | 2026-12-08 | tasks/archive/2026-12/TASK-0110-vn-handoff.md |
| TASK-0109 | french-learner | 留学剧情模式概念设计（Étrangère）：7 角色 + 文化差异边界 + 法语唯一通关货币 + 11 样例 patterns（schema 冻结），设计阶段完成 | 2026-12-08 | tasks/archive/2026-12/TASK-0109-yaya-visual-novel.md（编码另起任务；Inès 交叉身份待人工复核） |
| TASK-0107 | workbuddy-multi-account | 切号迁移根因修复：客户端进程名漏改（WorkBuddy-app.exe 未被 kill）+ 会话写入静默失败；只改代码不动私有数据 | 2026-12-07 | tasks/archive/2026-12/TASK-0107-client-process-stop-root-fix.md（开发+自测完成，真机切号待用户安排停机窗口） |
| TASK-0105 | tool_box 全局 | 项目专属 Python venv：统一启动脚本，根治 PATH 污染（系统 3.11 + --system-site-packages，放 data/cache/；3 个 bat 改造 + check_env.bat + 静态测试；8010 基线不变） | 2026-12-06 | tasks/archive/2026-12/TASK-0105-python-env-venv.md |
| TASK-0120 | pdf-translate-service | PDF 论文翻译售卖服务（混合引擎+公网交付）：禁译术语表锁公式图表、FastAPI 服务、三模式交付网站（mock 流程浏览器验收过），混合引擎待服务器实测 | 2026-11-22 | tasks/archive/2026-11/TASK-0120-pdf-translate-service.md |
| TASK-0089 | annual_report_reader | v1.3 公司详情侧滑抽屉（四公司板块点行钻取 + 三路径关闭 + 只读 DATA 不编造），74 项自检全过 + 真机全验 | 2026-11-21 | tasks/archive/2026-11/TASK-0089-company-drawer.md |
| TASK-0091 | annual_report_reader | Wave 1 车道 A：v2.0 财报语言（20 概念卡 + SM-2 复习 + i+1 分级 + 真实举例），103 项自检全过 + 真机全验 | 2026-11-21 | tasks/archive/2026-11/TASK-0091-v2.0-financial-language.md |
| TASK-0092 | annual_report_reader | Wave 1 车道 B：v2.2 看懂一个行业（上中下游地图 + 赚钱逻辑 + checklist + 一页纸导出），103 项自检全过 + 真机全验 | 2026-11-21 | tasks/archive/2026-11/TASK-0092-v2.2-industry-map.md |
| TASK-0093 | annual_report_reader | Wave 2：v2.1「这家公司干嘛的」故事化带读 + 纯前端规则式可追问问答（14 类意图 + 诚实降级三入口，126 项自检全过 + 真机全验） | 2026-11-21 | tasks/archive/2026-11/TASK-0093-v2.1-company-story.md |
| TASK-0088 | annual_report_reader | v1.2 视图化：真 Tab 切视图 + KPI 7→3 折叠 + 筛选栏收起 + 全景模式（对标同花顺/雪球，数据层零改动），56 项自检全过 + 真机 8 项 | 2026-11-21 | tasks/archive/2026-11/TASK-0088-view-tabs.md |
| TASK-0086 | annual_report_reader | Wave 0：v1.1「第一天，不懵」版本路线固化（文档+产品内路线图）+ 零基础引导层（定级 5 题 + 首屏降噪 + 今天读1家 + localStorage），36 项自检全过 | 2026-11-21 | tasks/archive/2026-11/TASK-0086-v1.1-onboarding.md |
| TASK-0078 | french-learner | Wave 2 车道 B：v3.3 语法微卡（50 卡 + 三嵌入，对齐后合并，路线图点亮） | 2026-11-21 | tasks/archive/2026-11/TASK-0078-v3.3-grammar-cards.md |
| TASK-0071 | french-learner | Wave 2 车道 B：v3.1 耳朵开口（听力强化：变速 + 精听 + 真实语速变体 1072 条，路线图点亮，merge c17f8e9） | 2026-11-21 | tasks/archive/2026-11/TASK-0071-v3.1-listening.md |
| TASK-0079 | french-learner | Wave 2 车道 A：v3.0 每天十五分钟（今日三件事 + XP 等级 + 真猫贴纸陪伴态，路线图点亮） | 2026-11-21 | tasks/archive/2026-11/TASK-0079-v3.0-daily-path.md |
| TASK-0069 | french-learner | Wave 1 收尾：v2.3 批次续跑（四轮补量至 106 篇四档各 ≥20 + 音频 536 条 + 抽检 0/5 误放，路线图 v2.3 点亮） | 2026-11-21 | tasks/archive/2026-11/TASK-0069-v2.3-batch-continue.md |
| TASK-0068 | french-learner | Wave 1 收尾：v3.2 发音教练端到端 ≤3s 调参（coach 专用 tiny 模型实测 0.62–0.84s；切页重叠缺陷+协商缓存根治 251d0e6） | 2026-11-21 | tasks/archive/2026-11/TASK-0068-v3.2-latency-tuning.md |
| TASK-0066 | french-learner | Wave 1 车道 B：v2.3 内容工厂（语料量产管线 + AI 审校 + 音频批量，批次 1 口径修订后达标） | 2026-11-21 | tasks/archive/2026-11/TASK-0066-v2.3-content-factory.md |
| TASK-0063 | french-learner | 补强总纲 v2.2–v4.1 落地 + 多会话并行开发机制（Wave 0/1 实战闭环，Wave 2 解锁） | 2026-11-21 | tasks/archive/2026-11/TASK-0063-master-plan-parallel.md |
| TASK-0070 | service_manager | `_load_state` 容错修复（损坏 JSON 备份重建 + 缺键补默认；unittest 22 例绿） | 2026-11-20 | tasks/archive/2026-11/TASK-0070-service-manager-loadstate-fix.md |
| TASK-0067 | french-learner | Wave 1 车道 C：v3.2 发音教练（词级时间戳 + 三池选句器 + 三维评分 + 中文反馈；端到端实测 ~3.6s 略超 3s 待调参） | 2026-11-20 | tasks/archive/2026-11/TASK-0067-v3.2-pron-coach.md |
| TASK-0065 | french-learner | Wave 1 车道 A：v2.2 零基础 A1 通路（定级四档24题 + A1语料10篇 + onboarding台阶路径，真机验收通过） | 2026-11-20 | tasks/archive/2026-11/TASK-0065-v2.2-a1-path.md |
| TASK-0064 | french-learner | Wave 0 地基拆分（app.py→12 routers + app.js→ES modules + worktree 脚本，A/B 行为一致） | 2026-11-20 | tasks/archive/2026-11/TASK-0064-wave0-foundation.md |
| TASK-0062 | french-learner | 使用反馈收集入口 v1：页脚按钮 + 方向+文字浮层 + 汇总端点 + 决策文档 | 2026-11-20 | tasks/archive/2026-11/TASK-0062-feedback-v1.md |
| TASK-0061 | french-learner | 路线图 v2.1 点亮（留存深化闭环，6/6 全亮） | 2026-11-20 | tasks/archive/2026-11/TASK-0061-roadmap-v21-lightup.md |
| TASK-0060 | french-learner | 留存激励 v1：今日小目标 + 接着上次 + 微进步 + streak 正向 | 2026-11-20 | tasks/archive/2026-11/TASK-0060-retention-v1.md |
| TASK-0059 | french-learner | 面客建设里程图 v1：大版本主题闭环 + 点亮 | 2026-11-20 | tasks/archive/2026-11/TASK-0059-roadmap-v1.md |
| TASK-0058 | french-learner | 成就系统 v1：真实事件判定 + GET /api/achievements | 2026-11-20 | tasks/archive/2026-11/TASK-0058-achievements-v1.md |
| TASK-0057 | french-learner | SM-2 到期调度：待复习队列端点 GET /api/review/due + 前端到期入口 | 2026-11-20 | tasks/archive/2026-11/TASK-0057-review-due-scheduler.md |
| TASK-0056 | workbuddy-multi-account | 任务迁移诚实降级：云端覆盖检测与明确提示 | 2026-11-20 | tasks/archive/2026-11/TASK-0056-migration-cloud-override-notice.md |
| TASK-0055 | tool_box 全局 | 工作流提效与状态一致性（三态验收/单一编号/两次规则） | 2026-11-20 | tasks/archive/2026-11/TASK-0055-工作流提效与状态一致性.md |
| TASK-0042 | annual_report_reader | h1_2026 分析台自检启动脚本（start.bat + selfcheck.py，22 项自检通过才打开页面） | 2026-11-20 | tasks/archive/2026-11/TASK-0042-h1-selfcheck-start.md |
| TASK-0052 | workbuddy-multi-account | 根治端口漂移与自动打开错服务（bind-first + 端口事实文件 + 服务身份校验 + 专属段 8010-8029） | 2026-11-20 | tasks/archive/2026-11/TASK-0052-port-registry-root-fix.md |
| TASK-0051 | annual_report_reader | 横向对比表补充「名词解释（小白版）」 | 2026-11-20 | tasks/archive/2026-11/TASK-0051-glossary-for-layman.md |
| TASK-0047 | french-learner | 「我的成长」视图 v1（真实数据聚合 + FALLBACK 假值修复） | 2026-11-19 | tasks/archive/2026-11/TASK-0047-growth-view-v1.md |
| TASK-0048 | french-learner | 复习卡加读音 + 记忆小账本上移免滚动 | 2026-11-19 | tasks/archive/2026-11/TASK-0048-review-audio-ledger-above.md |
| TASK-0049 | french-learner | 右栏布局方案E：账本吸顶条 + 生词满高（5版设计稿对比） | 2026-11-19 | tasks/archive/2026-11/TASK-0049-right-rail-plan-e.md |
| TASK-0050 | french-learner | 重置对话：UI 初始化 + 持久化同步清空（DELETE /api/chat/history） | 2026-11-19 | tasks/archive/2026-11/TASK-0050-reset-chat-persisted.md |
| TASK-0051 | french-learner | 前端显示审计 7 项修复（对比度/重置入口/空态/进度条/网格） | 2026-11-19 | tasks/archive/2026-11/TASK-0051-fix-display-audit-7.md |
| TASK-0052 | french-learner | 阅读完成落库 + 成长页阅读卡真实数据（幂等 reading_logs） | 2026-11-20 | tasks/archive/2026-11/TASK-0052-reading-complete-persist.md |
| TASK-0053 | french-learner | 首次引导 onboarding（≤3 步可跳过，方案F） | 2026-11-20 | tasks/archive/2026-11/TASK-0053-onboarding-3steps.md |
| TASK-0040 | french-learner | 学习进度持久化 P0：对话历史读回 + 假值清零 + 真实统计 | 2026-11-19 | tasks/archive/2026-11/TASK-0040-progress-persistence-p0.md |
| TASK-0031 | french-learner | 读音跟读闭环（P1）：🎙 ASR 近似比对 + 三档温和反馈 | 2026-11-19 | tasks/archive/2026-11/TASK-0031-pron-shadow-p1.md |
| TASK-0037 | workbuddy-multi-account | 切号任务列表迁移：接管客户端任务快照 | 2026-11-19 | tasks/archive/2026-11/TASK-0037-task-snapshot-migration.md |
| TASK-0041 | workbuddy-multi-account | start.bat 启动前自动清理旧服务（防旧代码残留） | 2026-11-19 | tasks/archive/2026-11/TASK-0041-start-bat-clean-old-service.md |
| TASK-0043 | workbuddy-multi-account | start.bat 启动后自动在浏览器打开面板（仿呀呀法语） | 2026-11-19 | tasks/archive/2026-11/TASK-0043-auto-open-browser.md |
| TASK-0045 | workbuddy-multi-account | 修切号凭据写回 PermissionError + 账号删除功能 | 2026-11-19 | tasks/archive/2026-11/TASK-0045-activate-write-and-delete-account.md |
| TASK-0046 | annual_report_reader | 31行业龙头年报本地带读（零GLM）+ 跨行业横向对比 | 2026-11-19 | tasks/archive/2026-11/TASK-0046-31行业龙头年报本地带读.md |
| TASK-0044 | workbuddy-multi-account | 端口可配 + 占用时自动回退（修复页面显示旧 JSON/僵尸端口） | 2026-11-19 | tasks/archive/2026-11/TASK-0044-port-fallback.md |
| TASK-0001 | tool_box 全局 | 项目初始化：搭建目录结构与文档体系 | 2026-11-16 | tasks/archive/2026-11/TASK-0001-项目初始化.md |
| TASK-0003 | tool_box 全局 | 工作流新增"方案确认"环节 | 2026-11-16 | tasks/archive/2026-11/TASK-0003-工作流新增方案确认环节.md |
| TASK-0004 | tool_box 全局 | 新增通用经验库 lessons.md | 2026-11-16 | tasks/archive/2026-11/TASK-0004-新增通用经验库lessons.md |
| TASK-0008 | annual_report_reader | 行业龙头年报带读工具（annual_report_reader） | 2026-11-17 | tasks/archive/2026-11/TASK-0008-annual-report-reader.md |
| TASK-0009 | service_manager | 服务管理工具（启动/重启/关闭服务） | 2026-11-17 | tasks/archive/2026-11/TASK-0009-服务管理工具.md |
| TASK-0010 | service_manager | 服务管理工具：修复停止/重启在异常场景下失效 | 2026-11-17 | tasks/archive/2026-11/TASK-0010-service-manager-fix.md |
| TASK-0011 | annual_report_reader | 修复 ZHIPU_API_KEY 在已运行进程中读不到导致报错 | 2026-11-17 | tasks/archive/2026-11/TASK-0011-zhipu-key-fallback.md |
| TASK-0012 | annual_report_reader | 年报章节定位多格式修复 + 原始 PDF 持久化保存 | 2026-11-17 | tasks/archive/2026-11/TASK-0012-chapter-locate-and-pdf-persist.md |
| TASK-0013 | french-learner | 呀呀法语（french-learner）前端 Demo | 2026-11-17 | tasks/archive/2026-11/TASK-0013-french-learner-demo.md |
| TASK-0014 | french-learner | 呀呀法语全栈版本（多智能体协作） | 2026-11-17 | tasks/archive/2026-11/TASK-0014-french-learner-fullstack.md |
| TASK-0015 | french-learner | 呀呀法语：本地 Whisper 语音识别根治 network 错误 | 2026-11-17 | tasks/archive/2026-11/TASK-0015-french-asr-local-whisper.md |
| TASK-0017 | french-learner | french-learner 关联 GitHub 远程并推送（SSH over 443） | 2026-11-17 | tasks/archive/2026-11/TASK-0017-french-learner-git-remote.md |
| TASK-0018 | french-learner | french-learner git 跟踪范围审查与 .env 防泄露修复 | 2026-11-17 | tasks/archive/2026-11/TASK-0018-french-learner-gitignore-audit.md |
| TASK-0019 | annual_report_reader | 2026 A股半年报分析台（annual_report_reader 扩展） | 2026-11-18 | tasks/archive/2026-11/TASK-0019-h1-2026-dashboard.md |
| TASK-0022 | french-learner | 呀呀法语阶段 0：CEFR 定级（wave 1） | 2026-11-18 | tasks/archive/2026-11/TASK-0022-french-placement-assessment.md |
| TASK-0023 | french-learner | 呀呀法语阶段 4：DELF B2 / TCF 冲刺（wave 2） | 2026-11-18 | tasks/archive/2026-11/TASK-0023-french-exam-sprint.md |
| TASK-0025 | tool_box 全局 | 全局地图与看板索引化（详情下沉到工具内部文档） | 2026-11-18 | tasks/archive/2026-11/TASK-0025-map-index-slim.md |
| TASK-0020 | french-learner | 呀呀法语一键启动脚本（自检 + 启动 + 健康检查 + 端口自动回退） | 2026-11-19 | tasks/archive/2026-11/TASK-0020-french-learner-oneclick-start.md |
| TASK-0016 | french-learner | 呀呀法语阶段二（GLM 可插拔重述 + i+1 输入流） | 2026-11-17 | tasks/archive/2026-11/TASK-0016-french-learner-phase2.md |
| TASK-0026 | annual_report_reader | 本体本地功能闭环测试 | 2026-11-19 | tasks/archive/2026-11/TASK-0026-本地功能闭环测试.md |
| TASK-0027 | french-learner | 读音功能修复：patterns 断链接通 + 覆盖 97.8% + 按钮音节文案 | 2026-11-19 | tasks/archive/2026-11/TASK-0027-pron-coverage-focus.md |
| TASK-0021 | french-learner | 生词卡前端重设计（自适应长内容 + 视觉统一） | 2026-11-19 | tasks/archive/2026-11/TASK-0021-wordcard-redesign.md |
| TASK-0030 | service_manager | service_manager 补单元测试（unittest，19 例） | 2026-11-19 | tasks/archive/2026-11/TASK-0030-service-manager-tests.md |
| TASK-0033 | french-learner | P2 融入点：分级阅读页逐词点击学发音（复用贴词气泡） | 2026-11-19 | tasks/archive/2026-11/TASK-0033-reading-word-popover.md |
| TASK-0034 | french-learner | 场景对话框逐词点击 + 🔗 连读迁移到对话气泡 | 2026-11-19 | tasks/archive/2026-11/TASK-0034-chat-inline-word-linking.md |
| TASK-0035 | french-learner | 连读提示独立试听 + 示例分别试听 + 生词卡保留简洁连读按钮 | 2026-11-19 | tasks/archive/2026-11/TASK-0035-linking-segment-audio.md |
| TASK-0036 | french-learner | 生词卡：删除连读按钮 | 2026-11-19 | tasks/archive/2026-11/TASK-0036-remove-vocab-link-btn.md |
| TASK-0038 | french-learner | 分级阅读接入连读教学（逐句 + 整篇原文） | 2026-11-19 | tasks/archive/2026-11/TASK-0038-reading-linking.md |
| TASK-0039 | french-learner | 连读块：删除内部整句行与整句示范按钮（去重复） | 2026-11-19 | tasks/archive/2026-11/TASK-0039-remove-inline-sent-dup.md |
| TASK-0054 | french-learner | 页脚手动重温引导入口（reopenOnboarding） | 2026-11-20 | tasks/archive/2026-11/TASK-0054-onboarding-reopen.md |
| TASK-0055 | french-learner | 水平画像 v1（skill_events+EWMA 懒计算+成长页五维卡） | 2026-11-20 | tasks/archive/2026-11/TASK-0055-skill-profile-v1.md |
| TASK-0056 | french-learner | ASR 端口冲突根治：8010→8011（避开 WorkBuddy multi-account） | 2026-11-20 | tasks/archive/2026-11/TASK-0056-asr-port-8011.md |
| TASK-0028 | tool_box 全局 | 夜班自动化 NightOps（23:00–09:00 无人值守迭代；**首夜实战验证通过**：13 任务归档 + v4.0 开发闭环 + 656 例新测试，全链路零人工交互） | 2026-11-21 | tasks/archive/2026-11/TASK-0028-night-ops.md |
| TASK-0084 | french-learner | 发音评分标准发音基线测试（TTS 锚点证伪 stability 假设、慢读反加分，校准建议 4 条待拍板） | 2026-11-21 | tasks/archive/2026-11/TASK-0084-pron-baseline-test.md |
| TASK-0085 | french-learner | 发音评分阈值校准 4 条（基线实测驱动：语速带 260/stability 双修/停顿 0.5s/撇号合并，标准 TTS 锚点 95-99） | 2026-11-21 | tasks/archive/2026-11/TASK-0085-pron-threshold-calibration.md |
| TASK-0080 | french-learner | v4.0 说得出口（口语四维测评 + 自适应定级；**真机验收通过**：雷达/降级诚实/B1 声明/CAT 跳题/满分 90/偏差解释 8 项全过 + D1/D2 缺陷修复复测） | 2026-11-21 | tasks/archive/2026-11/TASK-0080-fl-v40-speaking.md |
| TASK-0087 | french-learner | P1 修复：跟读评分脱敏落库（pron_score_logs 零文本零音频）+ 体检流利度接线点亮（**真机复测通过**；0086 与 annual_report_reader 重号，按先登优先改号） | 2026-11-21 | tasks/archive/2026-11/TASK-0087-pron-score-persist.md |
| TASK-0090 | french-learner | v4.1 口袋里的呀呀 + Mic Check（响应式/PWA/启动收敛/麦克风自检） | 高 | 进行中（worktree v4.1-mobile，分轮推进） | tasks/active/TASK-0090-v41-mobile-miccheck.md |
| TASK-0095 | service_manager | /api/logs 必 500 修复（__init__ 补实例绑定，create=True 规避去除） | 2026-11-22 | tasks/archive/2026-11/TASK-0095-sm-logs-instance-fix.md |
| TASK-0096 | tool_box 全局 | next_id 领号原子化工具（文件锁根治重号，AGENTS.md 修订提案并行） | 高 | 进行中（scripts/claim_id.py） | tasks/active/TASK-0096-claim-id-lock.md |
| TASK-0096 | tool_box 全局 | next_id 领号原子化工具（claim_id.py 文件锁，8 进程并发验证无重号；AGENTS.md 修订提案待用户） | 2026-11-22 | tasks/archive/2026-11/TASK-0096-claim-id-lock.md |
| TASK-0097 | french-learner | 缺陷清单修复批 5 项（grade 兜底/去重/rating 校验用例收口/死分支清理，515 绿已合并 main） | 高 | 已完成（2026-11-22 归档） | tasks/archive/2026-11/TASK-0097-fl-defect-batch.md |
| TASK-0098 | french-learner | 缺陷卫生批 2（游标加锁 20 线程验证/异常收窄/EXAM 契约对齐，516 绿已合并 main） | 中 | 已完成（2026-11-22 归档） | tasks/archive/2026-11/TASK-0098-fl-hygiene-batch2.md |
| TASK-0099 | french-learner | 前端测试基建（零构建 node:test 132 例，10 文件；shadow.js 混淆对死代码等 6 项发现） | 中高 | 已完成（2026-11-22 归档） | tasks/archive/2026-11/TASK-0099-fl-frontend-test-infra.md |
| TASK-0100 | french-learner | 前端纯函数提取+测试扩展（里程碑第 100 个任务；TASK-0099 D-6 实施） | 中高 | 进行中（worktree pure-extract） | tasks/active/TASK-0100-fl-frontend-pure-extract.md |
| TASK-0101 | french-learner | 缺陷修复批 2（shadow 混淆对死代码 + micJudge 空串误判） | 中 | 进行中（worktree fix-batch2） | tasks/active/TASK-0101-fl-defect-batch2.md |
| TASK-0102 | pdf-translate-service | PDF 翻译服务 0 成本公网部署（WorkBuddy 引导页 + ModelScope 创空间同源前端真实后端，全链路跑通） | 2026-11-23 | tasks/archive/2026-11/TASK-0102-pdf-translate-deploy.md |
| TASK-0104 | workbuddy-multi-account | 修复客户端 5.12.3 升级后凭据助手 HELPER_PROTOCOL（运行时路径适配：解密走 versions/*/WorkBuddy-app.exe，重启 UI 仍走启动壳；39/39 单测 + 真机验收通过） | 2026-12-06 | tasks/archive/2026-12/TASK-0104-credential-helper-runtime-path.md |
