# TASK-0159 修复签到谎报成功与凭据快照失效

- **状态**：已完成（真机验收 1-5 通过；验收 6 定时日志仅开发/静态核验，待真机 9:00 触发）
- **优先级**：高
- **项目**：tools/workbuddy-multi-account
- **创建日期**：2026-12-15
- **完成日期**：

## 原始需求

> 现在自动签到功能也有问题，点击显示签到成功，但是没有成功的记录，积分也没增加，多次点击都说签到成功

## 需求分析

- **目标**：签到失败必须如实反馈（不再谎报成功）；顺带根治把网络/401 空响应当"今日已签"、refresh 快照刷错账号两个隐患；恢复 my-second 真实签到。
- **改动点**（引用 `docs/project_content.md` 第 75 行 workbuddy-multi-account 条目）：
  - `api/checkin.py` start_checkin 响应判定
  - `services/workbuddy_client.py` is_already_checked_in、`services/checkin_service.py` 调用处
  - `static/index.html` checkinOne / checkinAll 提示
  - `services/scheduler.py` 定时日志统计
  - `services/account_service.py` refresh_snapshot uid 一致性校验
  - 新增 `tests/test_checkin.py`；补 refresh 校验用例
- **涉及数据**（引用 `docs/data_content.md` 第 96/98 行）：
  - `tools/workbuddy-multi-account/workbuddy.db`（checkin_records 只在真实成功时写）
  - `tools/workbuddy-multi-account/credentials/<account_id>.info`（凭据快照，含 token，严禁入库）
  - 客户端凭据 `~/.workbuddy/auth/workbuddy-desktop.info`（5.13.1+ 新布局，只读/refresh 复制）

## 方案（已确认）

> 用户 2026-12-15 结构化拍板：全套开工 + 授权刷新 my-second 快照并触发真签到 + 由 AI 重启 8010 服务。

- **实现思路**：
  1. `start_checkin` 以 `result["daily_checkin"]["success"]` 为唯一真相；失败返回 422 + 真实 message，前端 catch 直接显示原因，checkinAll 的 fail 计数自然正确（另收集首个原因展示）。
  2. `is_already_checked_in` 带 HTTP code：仅 2xx 空 body / 400+code10001 / msg 含"已签"算幂等；401、网络错误无 body 不再算"今日已签"，避免假 success + 0 分记录。
  3. `scheduler` 与前端按真实结果统计/提示；`refresh_snapshot` 用 `read_uid_from_credential` 比对旧快照与新凭据 uid，不符则拒绝（防止 3773 凭据被刷进 849f 账号）。
  4. 单测锁定上述分支；重启 8010 使新代码生效；刷新 my-second 快照并真实签到验证 +100 与记录写入。
- **改动点清单**：见「改动点」，另 README 更新日志、两地图索引、lessons、日志、看板。
- **风险与限制**：
  - 代码只能修"谎报"，不能让已吊销 token 凭空签到；两份快照实测 401（JWT 未过期，服务端吊销），当前客户端凭据 uid=3773 有效。
  - my-work（849f）须用户先在客户端切到该号登录后才能 refresh；本任务不切号、不强杀客户端。
  - 重启 8010 会停掉用户用 bat 启动的 PID 19360 窗口；客户端不受影响。
  - 真签到会向云端领取今日积分（不可逆），用户已授权，仅限 my-second 一次。
- **用户确认日期**：2026-12-15

## 子任务

- [x] 1. 领号登记（计数器→160，独立提交 `03c65db`）
- [x] 2. API 层按真实签到结果返回
- [x] 3. is_already_checked_in 收紧 + scheduler/前端统计与提示
- [x] 4. refresh_snapshot uid 一致性校验
- [x] 5. 新增单测 + 全套回归 + 路由注册核验（112/112 绿）
- [x] 6. 重启 8010（不碰客户端）+ 刷新 my-second 快照 + 真签到验证
- [x] 7. 收尾归档：README/project_content/lessons/日志/看板/精确暂存提交

## 验收标准

> 三态：`[x]` 真机验收通过 / `[~]` 开发完成或自测通过、待真机 / `[ ]` 未完成。

- [x] 1. 凭据 401 时 `POST /api/checkin/start` 返回 422 且 detail "登录态失效，请重新 bind"；面板前端按 `dc.success` 显示失败原因（首页 no-store 已生效）。真机 curl 核验 HTTP=422。
- [x] 2. daily-checkin 401/网络错误空 body 不判"今日已签"、不写 0 分记录；2xx 空 body 与 400+10001 仍幂等。单测 `test_checkin.py` 覆盖 + 失败结果落库 0 行验证。
- [x] 3. refresh uid 不符 → 422 `UID_MISMATCH` 且快照文件未覆盖；真机 my-work refresh 返回该错，单测双例。
- [x] 4. 全套 112/112 绿（98 原有 + 14 新增），`/api/checkin/start|records|stats` 与 refresh 路由注册核验通过。
- [x] 5. 真机：my-second refresh 后签到 +100，云端 2400→2500、`today_checked_in=true`、streak 25，本地新增 5 条记录（daily 100 + 4 growth 0），stats 当日 100 分；my-work 如实报 401。
- [~] 6. 定时签到日志按真实结果统计（代码完成 + 单测/静态核验，未等真机 9:00 触发）。

## 变更记录

- 2026-12-15 创建；根因由 `checkin-activity-status` 三份凭据只读探测（401/401/200）+ 最后成功记录 12-14 00:25 + API 无条件 success:true 三方实证锁定。
- 2026-12-15 完成：全套方案落地，真机 +100 到账，8010 重启为 PID 20624（用户 bat 窗口按授权替换），客户端未动；my-work 需用户切号登录后自行刷新快照。
