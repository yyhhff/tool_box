# 夜班任务池（night_backlog）

> **用途**：每晚 23:00 夜班总指挥巡库后刷新本文件（章程见 `docs/night_ops.md` 第 4 节），白天用户也可往里添加想让我夜间做的事。
> **规则**：每晚启动时全量刷新（不是追加）；条目编号 NB-NNN 每晚从 NB-001 重新计；"来源"写白名单文档路径；级别=实施（可直接做）/ 提案（超范围，只写方案）/ 观察（让路或记录）。

## 今晚任务池

> 2026-11-20 23:0x 首启巡库。摘要：service_manager 19/19 绿、french-learner pron_coach 15/15 绿；workbuddy 处并行会话工作现场（暂缓全线）；annual_report_reader / xhs_crawler 无测试（补测任务有效）。

| 编号 | 项目 | 描述 | 来源 | 级别 | 优先级 | 状态 |
|------|------|------|------|------|--------|------|
| NB-001 | service_manager | `_load_state` 容错：补缺失服务默认键 + JSON 损坏时备份原文件并重建默认结构（昨 NB-006 转正，属优化项，用户指示直接实施） | TASK-0030 子 agent 发现的真实缺陷 | 实施 | 高 | 已完成（TASK-0070，22 例绿，2026-11-20 夜班） |
| NB-002 | annual_report_reader | 补 fetcher/extractor 纯逻辑 unittest（不触网、不调 GLM） | 巡库：无测试资产 | 实施 | 中高 | 已完成（TASK-0071，101 例绿，2026-11-20 夜班） |
| NB-003 | xhs_crawler | 纯逻辑 mock 测试（登录双信号判定/风控熔断等 TASK-0006/0007 逻辑单元，**不真机**） | 巡库 + 红线 2.3 | 实施 | 中 | 已完成（TASK-0072，126 例绿，2026-11-21 凌晨） |
| NB-004 | french-learner | backend/tests 缺 `__init__.py`，`unittest discover` 不可导入（现用 `python -m unittest tests.test_pron_coach` 可跑，15 例绿）；补 `__init__.py` 使两种方式兼容 | 巡库发现 | 实施 | 低 | 已完成（french-learner 提交 6dbb075，discover 15/15 绿） |
| NB-005 | workbuddy-multi-account | **并行会话现场**：TASK-0052 端口注册表根治未提交（10 文件 M + port_registry.py 未跟踪）+ TASK-0068/0069 已领号 → 夜班让路，workbuddy 全线暂缓至现场提交 | §6.1 基线观察 | 观察 | - | 让路 |
| NB-006 | xhs_crawler | TASK-0005/0006/0007 真机验收——**夜间禁区（红线 2.3）** | 看板活动任务 | 提案 | 低 | 晨起定夺 |
| NB-007 | french-learner | TASK-0029/0032 待用户真机验收（夜间不碰）；TASK-0068/0069 并行会话进行中（不碰） | 看板 | 观察 | - | 不碰 |

**任务池耗尽预案**（§4.3）：深度巡库 → 智能生成提案：优化项直接实施 / 新增需求写入本表提案行等用户排期。

## 深度巡库补货（2026-11-21 00:1x，§4.3 触发）

> 侦察员深度扫描产出 12 个优化项 + 7 个等排期项。已即时完成 OP-09/10（地图同步，提交见夜报）。剩余排产：

| 编号 | 项目 | 描述 | 级别 | 规模 | 状态 |
|------|------|------|------|------|------|
| OP-01 | service_manager | server.py 6 条 Flask 路由 test_client 测试（照 xhs_crawler 先例） | 实施 | S | 已完成（TASK-0073，22 例绿；附带证实 /api/logs 必 500 缺陷待白天修） |
| OP-02 | annual_report_reader | memory.py save/record 系补测（mock CONFIG_PATH/INDEX_PATH 模式已成熟） | 实施 | M | 已完成（TASK-0074，17 例绿，三常量齐 mock 发现） |
| OP-03 | annual_report_reader | server.py 6 路由 test_client 测试（mock industry.select/_run_pipeline） | 实施 | M | 已完成（TASK-0077，36 例绿，缺陷 2 项记录） |
| OP-04 | annual_report_reader | analyzer.py GLM 链路 mock 测试（mock OpenAI client，零真实调用） | 实施 | M | 已完成（TASK-0081，24 例绿，fail-loud 哨兵直证） |
| OP-05 | french-learner | backend 批 1：srs.py（SM-2 纯函数）+ assessment.py 判分（与 texts.json 现场零冲突，只新增 tests 文件） | 实施 | S-M | 已完成（TASK-0075，63 例绿，7 项缺陷清单待白天裁定） |
| OP-06 | french-learner | backend 批 2：ai.py recast 降级判定表 9 条逐条覆盖（urllib 全 mock） | 实施 | M | 已完成（TASK-0076，39 例绿，契约偏差 5 处 + 缺陷 4 项记录） |
| OP-07 | french-learner | backend 批 3：exam.py 判分/敏感字段投影/重复交卷幂等（GLM mock） | 实施 | M | 已完成（TASK-0082，61 例绿，247 合并；契约偏差 1 项记录） |
| OP-08 | french-learner | backend 批 4：pronunciation.py 规则加载校验 + db.py tmp DB CRUD | 实施 | M | 已完成（TASK-0083，130 例绿，377 合并；真实库 md5 双保险） |
| OP-11 | tool_box 全局 | _template README 补"测试"小节（test_*.py 命名 + unittest discover 约定） | 实施 | S | 低优先 |
| OP-12 | tool_box 全局 | lessons.md 补"纯逻辑单测红线落法三件套"通用经验（TASK-0071/0072 验证有效） | 实施 | S | 低优先 |

## 今晚满额排产（2026-11-21 复盘后预排，分支即授权 + token 最大化）

| 编号 | 项目 | 描述 | 规模 | 依据 | 状态 |
|------|------|------|------|------|------|
| WV41-A | french-learner | **v4.1 口袋里的呀呀 + Mic Check**（响应式布局+PWA manifest/SW+启动收敛单入口+局域网；麦克风自检四步流：电平条/简单句跟读/复听对比/ASR 反馈，提案 mic-check-proposal.md）| L | 依赖全满足（全版本点亮）；用户拍板 A | 今晚认领 worktree v4.1-mobile |
| ARR-POL | annual_report_reader | **二期政策接入**（README 明文二期，policy_context 参数已预留；worktree arr-policy）| L | 分支即授权 | 今晚认领 |
| REF-AI | french-learner | chat except Exception 收窄（编程错误与网络错误分判）+ 48000 摘要硬切改按句子边界（缺陷清单）| S | 分支即授权 | 分支直做 |
| SM-F1 | service_manager | /api/logs 实例绑定一行修复（ServiceManager.__init__ 补 self.CACHE_DIR/LOGS_DIR，/api/logs 必 500 缺陷）| S | TASK-0073 已证实，用户验收过方向 | main 直改边界（单行修复） |
| LOCK-1 | tool_box 全局 | next_id 计数器原子性根治（文件锁，MASTER_PLAN 风险 5 另行立项→分支即授权转实施）| M | 首夜重号实证 0086/0070/0079 | 分支直做 |
| OP-F | french-learner | speaking.py 常量同步已在校准轮完成 ✅ | — | — | 已闭环 |

**workbuddy 全线维持让路**（并行现场未收口，blocked 不变）。

## 呀呀法语 Wave 3/4 开发（用户 2026-11-21 凌晨指示加入）

| 编号 | 项目 | 描述 | 级别 | 状态 |
|------|------|------|------|------|
| WV3-A | french-learner | **v4.0 说得出口**（口语四维体检报告 + CAT 自适应定级 + B1 判据文档化；依赖 v3.0 已合并 ✓；认领车道 A，worktree v4.0-speaking） | 实施 | 已认领（TASK-0080，进行中） |
| WV4-D | french-learner | **v4.1 口袋里的呀呀**（响应式布局 + PWA manifest/SW + 启动脚本收敛单入口 + 局域网访问；依赖"全部已合并"——v3.3 已点亮，但 **v4.0 仍待集成且 MASTER_PLAN 明文 v4.1"必须独占收尾"**） | 实施 | **blocked（依赖未满足）**：等 v4.0 集成合并后认领（集成门归集成会话/用户） |

**新增需求（等用户排期，夜间不实施）**：ARR 二期国家政策接入（README 明文二期）；night_ops.md §7 编号规则同步 AGENTS.md 计数器制（章程夜间无权改，晨起请确认）；data/cache 散落脚本清理（删文件边界需用户判定）；next_id.txt 计数器原子性根治（文件锁，MASTER_PLAN 风险 5 另行立项）+ **计数器与看板脱节校准**（next_id=78 但 0078/0079 已被看板占用，夜班跳号至 80）；french-learner content_pipeline 测试（TASK-0066/0069 车道归档后开放）；routers 集成测试（规模 L 单独立项）；xhs 真机验收（NB-006）。

## 历史参考

- 每晚执行结果见 `tasks/night_reports/YYYY-MM-DD.md`；blocked 项的处理建议也记录在夜报中。
- 2026-11-19 演练：service_manager 单测 19 例落地（TASK-0030，已归档）。
| OP-F | french-learner | routers/speaking.py 常量同步：WPM_COMFORT_HIGH 160→260、PAUSE_GAP_SEC 0.35→0.5（对齐 TASK-0085 校准口径；当前流利度降级不出分暂无影响） | TASK-0085 缺陷记录 | 实施 | S | 待排产 |
| WV-MIC | french-learner | **麦克风与收音自检 Mic Check**（四步流：设备检测+电平条/简单句跟读/复听对比/ASR 转写反馈，三态判定；规模 M）——提案已拍板（2026-11-21 用户选 A）**并入 v4.1** 一起实施；提案全文 tasks/active/mic-check-proposal.md | 用户需求（已拍板） | 实施 | 随 v4.1 认领一并实施 |

## 今晚任务池（2026-11-22 00:0x 首启刷新）

> 巡库结论：并行会话已三车道占领 ARR（TASK-0091 v2.0 财报语言 / 0092 v2.2 看懂行业 / 0093 v2.1 公司干嘛——看板登记，让路维持）；french-learner v4.0/v4.1 已交付（0090 待真机验收）；workbuddy 现场 14 项未收口（让路）。计数器 94（并行会话推进），领号 94→95 校准通过。

| 编号 | 项目 | 描述 | 来源 | 级别 | 优先级 | 状态 |
|------|------|------|------|------|--------|------|
| NB-A1 | service_manager | /api/logs 实例绑定一行修复（ServiceManager.__init__ 补 self.CACHE_DIR/LOGS_DIR——/api/logs 必 500 缺陷，TASK-0073 证实） | 缺陷清单 | 实施 | 高 | ✅ 已完成（TASK-0095，44 例绿） |
| NB-A2 | annual_report_reader | REF-AI：analyzer.py chat except 收窄 + 48000 摘要句子边界切——**blocked：并行会话 v2.0 财报语言车道占用 analyzer.py，撞车风险**（任务池原误标 french-learner，勘误） | TASK-0081 缺陷清单 | 实施（blocked） | 高 | blocked，待 v2.0 车道集成 |
| NB-A3 | tool_box 全局 | LOCK-1：next_id 领号文件锁（scripts/claim_id.py 原子领号 + 陈旧锁恢复；AGENTS.md 流程更新为提案）——**本轮主活**（无冲突） | MASTER_PLAN 风险 5 | 实施 | 中高 | 实施中（TASK-0096） |
| NB-A4 | workbuddy | 现场让路观察（14 项未提交，白天遗留） | §6.1 | 观察 | - | 让路 |
| NB-A5 | ARR | 三车道全被并行会话认领（0091/0092/0093）——全让路 | 看板 | 观察 | - | 让路 |
| NB-A6 | 各工具 | 深度补货储备：缺陷清单 29 项中可分支直修项（chat 并发游标无锁/collect_input_words 静默忽略等）逐项评估 | TASK-0075/0076/0083 缺陷清单 | 储备 | 中 | 排产中 |

- 授权模型：分支即授权（§2）——NB-A2/A3 分支直做，NB-A1 main 直改边界（单行）
| WV42-AND | french-learner | **v4.2 候选：Android 壳 APK（Capacitor）**——可行性侦察完成：Java 17 ✓ / Node 24 ✓ / **Android SDK ✗（硬缺口）**。blocked：环境搭建需拍板（用户装 Android Studio / 授权夜班下载 commandlinetools ~150MB 装项目本地）。技术路线已明确：Capacitor 打包现前端 + cleartext 直连局域网 | 分支即授权侦察 | 实施（blocked：环境） | 待拍板 |

## 今晚任务池（2026-11-21 23:16 窗口首启刷新）

> 巡库结论：全仓 4 套件全绿（SM 44 / ARR 178 / XHS 126 / FL 506——v4.0/v4.1 集成后基线）；workbuddy 现场 14 项仍未收口（mtime 11-20 12:39，白天遗留，让路维持）；ARR 三车道并行会话占用（让路）。v4.0/v4.1 已交付待真机验收（TASK-0080/0090 active）。

| 编号 | 项目 | 描述 | 来源 | 级别 | 优先级 | 状态 |
|------|------|------|------|------|--------|------|
| NB-B1 | french-learner | **前端测试基建（零构建）**：node:test 骨架 + 纯函数抽测（雷达坐标计算/词归一化 normalize_words/游标轮转）——前端目前零自动化测试，补基建后 Mic Check/雷达等纯逻辑可回归 | 深度补货 | 实施 | 中高 | 待实施 |
| NB-B2 | french-learner | v4.0/v4.1 真机验收（TASK-0080/0090）——**用户手活，夜班不可代** | 看板 | 提案 | 高 | 等用户 |
| NB-B3 | workbuddy | **测试基建缺陷（新发现）**：unittest 跑测试卡死——auth-write 重试循环挂起（Errno 13 denied，Temp 目录权限/杀软干扰推测）+ 现场 14 项仍未收口 | TASK-0095 复查 | blocked | 高 | **白天排查**：测试夹具 auth 写路径改用 pytest tmp_path 显式目录 / 杀软白名单 |
| NB-B3b | workbuddy | 测试覆盖补建（3 文件：account_service/task_snapshot/port_registry）——**等 NB-B3 排查 + 现场收口** | 深度补货 | 实施 | 中 | blocked |
| NB-B4 | ARR | 三车道并行会话占用（v2.0/v2.2/v2.1——看板确认已完成） | 看板 | 观察 | - | 让路 |
| NB-B6 | **pdf-translate-service（新工具）** | **测试覆盖补建**（TASK-0120 进行中：mock 引擎链路浏览器验收通过）——等 TASK-0120 收口后补基础测试（mock 引擎纯函数/混合引擎路由判定） | 深度补货 | 实施 | 中 | **纳入夜班范围**（新工具第六项） |
| NB-B5 | xhs_crawler | TASK-0002/0005/0006/0007 真机验收——红线 2.3 夜间禁区 | 看板 | 提案 | 低 | 晨起定夺 |
