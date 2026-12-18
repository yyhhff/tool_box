# TASK-0160 修复签到「网络不可达」：失效注册表代理吞异常

- **状态**：进行中
- **优先级**：高
- **项目**：tools/workbuddy-multi-account
- **创建日期**：2026-12-18
- **完成日期**：

## 原始需求

> 签到显示网络不可达

## 需求分析

- **目标**：让 8010 服务在无 IDE 会话代理变量时也能正常请求云端签到接口，失败原因不再被静默吞掉。
- **改动点**（引用项目地图 `docs/project_content.md`）：`tools/workbuddy-multi-account/services/workbuddy_client.py` 的 `_request`（唯一 HTTP 出口）；`tests/test_workbuddy_client.py`。
- **涉及数据**（引用数据地图 `docs/data_content.md`）：客户端凭据 `~/.workbuddy/auth/workbuddy-desktop.info`、`credentials/<account_id>.info`；`workbuddy.db` 的 `accounts.status` / `checkin_records`。

## 方案（已确认）

> 2026-12-18 用户确认「全套开工」；服务重启由用户自己重开 `start.bat`；授权 status + my-work 真签到验收。

- **实现思路**：`_request` 改用显式 `build_opener(ProxyHandler(getproxies_environment()), HTTPSHandler(context=...))` —— 代理只认显式环境变量（有效时用之），没有就直连，**忽略 Windows 注册表的失效代理**；保持 SSL 证书校验与 `REQUEST_TIMEOUT`。`except` 打印一行 url + 异常，不再静默返回 -1。
- **改动点清单**：
  - `services/workbuddy_client.py`：opener 构造与 `_request` 改写 + 异常日志
  - `tests/test_workbuddy_client.py`：补代理策略回归用例
  - `README.md`（更新日志）、`docs/project_content.md`、`docs/lessons.md`、`.workbuddy/memory/2026-12-18.md`、任务卡/看板
- **风险与限制**：注册表代理今后不再自动生效；若网络必须走代理，需在启动前显式设 `HTTPS_PROXY`（bat 加一行）。真机 my-work 签到会领 +100 积分，不可逆（用户已授权）。服务须由用户重开 bat 启动才生效，且能保持脱离会话进程树。
- **用户确认日期**：2026-12-18

## 子任务

- [ ] 1. 领号登记（计数器→161，独立提交）
- [ ] 2. `_request` 显式 opener 代理策略 + 异常日志
- [ ] 3. 补单测 + 全套回归 + 路由核验
- [ ] 4. 用户重开 bat 后真机：status online + my-work 真签到
- [ ] 5. 收尾归档：README/地图/lessons/日志/看板/精确暂存提交推送

## 验收标准

> 每条验收标注状态：`[x]` 已完成并真机验收 / `[~]` 开发完成或自测通过、待真机 / `[ ]` 未完成。真机未验不得勾 `[x]`。

- [ ] 1. 服务进程环境（无 IDE 代理变量、注册表代理指向失效 7877）下，`WorkBuddyClient.checkin_status()` 返回 200 而非 -1。
- [ ] 2. 显式 `HTTP_PROXY`/`HTTPS_PROXY` 环境变量存在时仍走该代理；无环境变量时不读注册表代理（单测锁定）。
- [ ] 3. `_request` 异常有日志输出（url + 异常类型），不再静默吞掉。
- [ ] 4. 全套单测绿（项目 venv），路由注册正常。
- [ ] 5. 真机：`GET /api/accounts/{id}/status` 返回 `online`；my-work 签到真实成功（+100、写入记录、云端积分增加），不再报「网络不可达」。
- [ ] 6. 兜底/降级路径已检查：401/403 仍报「登录态失效」、2xx 空 body 与 400+10001 仍幂等；失败不再写 0 分假成功记录（沿用 TASK-0159 判定）。

## 变更记录

> 只记关键决策与偏差（1-3 行），不写逐日流水账。
- 2026-12-18 创建；根因由 `getproxies()` = `127.0.0.1:7877` + `ConnectionRefusedError(10061)` + 服务 env 复现 -1 / 显式 opener 复现 200 三方实证锁定，非云端故障或凭据失效。
