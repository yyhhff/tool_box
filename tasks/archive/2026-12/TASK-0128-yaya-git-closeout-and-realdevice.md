# TASK-0128 yaya 收口：french-learner 独立仓 Git 清理 + OTP 真机补验闭环

- **状态**：已完成（A 独立仓推送 0/0；B 真机闭环通过，verify=OK/insert=OK/id=2）
- **优先级**：高
- **项目**：tools/french-learner
- **创建日期**：2026-12-10
- **完成日期**：2026-12-10

## 原始需求

- 用户："按计划继续yaya的下一步研发或其他任务"，随后确认先做 A（Git 收口）+ B（真机补验闭环）。

## 需求分析

- **目标**：
  1. A：french-learner 独立仓本地领先 54 提交 + 工作区 30 改动 + 大量未跟踪文件未推。甄别后把真正该入库的源码/文档/测试分主题提交推送，把陈旧副本与内部配置挡在 .gitignore 外。
  2. B：OTP 发码频控冷却后，用抗重启脚本闭环 TASK-0126（relay prefer 端到端写入回读 id）+ TASK-0125（enforce 态 start/step/state）。
- **改动点**（引用 `docs/project_content.md`）：
  - `tools/french-learner/.gitignore`：新增 `deploy_workbuddy_cloud/`、`.workbuddy/` 排除
  - 独立仓工作区 30 已跟踪改动 + 应入库的未跟踪源文件
- **涉及数据**（引用 `docs/data_content.md`）：
  - 无变更；`data/cache/yaya-otp-state.json` 为测试凭证（已忽略，用完删）

## 方案（已确认）

> 用户 2026-12-10 选 A+B 两项。

- **实现思路**：
  - A：先把 78MB 陈旧部署副本 `deploy_workbuddy_cloud/` 与内部 `.workbuddy/` 加 ignore；核对剩余未跟踪文件无凭证/大文件；按主题分 commit；push（54 历史提交随之上去）。
  - B：用 `tests/e2e/otp_resilient.sh` 走 send→用户给码→verify 两阶段，一次发码不重试；verify 输出回读 id 即 TASK-0126 RR-1 闭环；再看 enforce 态 VN 闭环。
- **改动点清单**：
  - [ ] .gitignore 两条排除规则
  - [ ] 分主题 commit + push 独立仓
  - [ ] OTP send（拿到 verificationId）
  - [ ] 用户提供验证码 → verify → 回读 id
  - [ ] enforce 态 VN start/step/state 补验（视验证码链路情况）
  - [ ] 更新 TASK-0125/0126 任务卡 + 本任务归档
- **风险与限制**：
  - OTP 频控 10min≤3/hour≤5，命中 429 即退不重试；发码冷却需等最早一次满 1 小时
  - `deploy_workbuddy_cloud/` 是 12-07/08 旧云版部署包（78MB 含模型权重），已被单账号方案取代，不入库
  - 独立仓 push 把 54 个历史提交一次性推上去
- **用户确认日期**：2026-12-10

## 子任务

- [x] 领号登记（本文件 + next_id 128→129 + 看板）
- [x] A：.gitignore 排除陈旧副本/内部配置（deploy_workbuddy_cloud/ + .workbuddy/）
- [x] A：核对暂存区无敏感文件（vn_redline_scan 命中为正则字面量非凭证；双副本 md5 一致；yaya.db 备份后还原）→ 分 5 主题 commit → push 成功
- [x] B：OTP send（一次）→ 命中服务端频控 429，脚本按纪律退出、未重试、凭证未误写
- [x] B：等冷却后重发成功 → 用户给码 142160 → verify=OK/insert=OK/回读 id=2（TASK-0126 RR-1 闭环）
- [x] B：诊断并修复 verify EMPTY 根因——缺 isExistingUser（SDK 据此选 signIn/signUp）；脚本补传该位 + 打印 v.error + 失败保留凭证
- [x] 收尾：更新任务卡、归档、地图、git 收口
- [ ] B：enforce 态 VN start/step/state 补验 → 未做，列为可选后续（本次真机已验 login+写入闭环，VN enforce UI 闭环仍需专门一轮）

## 验收标准

- [x] `[真机]` 独立仓 push 成功（7c6c294..82978c2），本地与 origin/main 0/0
- [x] `[真机]` 78MB 陈旧副本与内部配置未入库（git ls-files 确认仅 7 个小文件历史遗留、无大文件/凭证/.workbuddy）
- [x] `[真机]` TASK-0126 RR-1：verify=OK + 写入 dialogue_turns 回读 id=2（prefer 头透传端到端生效，真机 UI 闭环）
- [ ] `[ ]` TASK-0125 enforce 态 start/step/state 真机闭环：未做，列为可选后续
- [x] `[自测]` otp_resilient.sh 语法检查通过；isExistingUser 缺失根因已修复并真机验证

## 变更记录

- 2026-12-10 创建：用户选 A（Git 收口）+ B（真机补验）。
- 2026-12-10 A 完成：独立仓 5 主题提交 + push（0/0）；陈旧副本加 ignore、yaya.db 运行时写入备份后还原未入库。
- 2026-12-10 B 受阻：send 命中服务端频控 429（服务端记录不可见，本地痕迹是 12-09），脚本按纪律退避未重试；待最早发码满 1 小时后重发。
- 2026-12-10 脚本增强（3 处，正当修复非需求扩张）：① ERR 分支解析 429 响应 retry_after 给出确切冷却秒数；② verify 打印 v.error（原只看 v.data，EMPTY 时看不到真因）；③ 失败时保留凭证供同码重试（原来无论成败都删，浪费验证码）。
- 2026-12-10 B 真机闭环：冷却后 send 成功落盘，用户给码 142160；首验 verify=EMPTY——根因是落盘凭证只有 vid、缺 isExistingUser，SDK 据此位选 signIn/signUp，缺失导致 verifyOtp 返回空 data。从 sessionStorage（15min TTL 内，AGE=274s）恢复完整 vid + isExistingUser=true 重建凭证，verify 脚本补传该位后重试：verify=OK / insert=OK / id=2。TASK-0126 RR-1 与登录闭环真机通过。根 .gitignore 新增 tools/data/cache/ 挡住 OTP 凭证落点。
