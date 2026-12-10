# TASK-0128 yaya 收口：french-learner 独立仓 Git 清理 + OTP 真机补验闭环

- **状态**：A 完成（独立仓已推送 0/0）；B 受阻于服务端发码频控（429），待冷却补验
- **优先级**：高
- **项目**：tools/french-learner
- **创建日期**：2026-12-10
- **完成日期**：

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
- [ ] B：等冷却后重发 → 用户给码 → verify → 回读 id
- [ ] B：enforce 态 VN 补验
- [ ] 收尾：更新任务卡、归档、地图、git 收口

## 验收标准

- [x] `[~]` 独立仓 push 成功（7c6c294..82978c2），本地与 origin/main 0/0
- [x] `[~]` 78MB 陈旧副本与内部配置未入库（git ls-files 确认仅 7 个小文件历史遗留、无大文件/凭证/.workbuddy）
- [~] B 发码命中频控 429，按纪律退避；verify 回读 id 待冷却后补验（TASK-0126 RR-1 仍未闭环）
- [ ] `[ ]` TASK-0125 enforce 态真机闭环
- [ ] `[ ]` 三态标注准确，未真机项不勾 `[x]`

## 变更记录

- 2026-12-10 创建：用户选 A（Git 收口）+ B（真机补验）。
- 2026-12-10 A 完成：独立仓 5 主题提交 + push（0/0）；陈旧副本加 ignore、yaya.db 运行时写入备份后还原未入库。
- 2026-12-10 B 受阻：send 命中服务端频控 429（服务端记录不可见，本地痕迹是 12-09），脚本按纪律退避未重试；待最早发码满 1 小时后重发。注：脚本吞掉了 SDK error 里的 retry_after，下次可改进为解析该字段给出确切冷却秒数。
