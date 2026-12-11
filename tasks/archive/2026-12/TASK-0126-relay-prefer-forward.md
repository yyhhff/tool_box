# TASK-0126 修复 cloud_relay 丢失 prefer 头导致 SDK 写入拿不到新行 id

- **状态**：已完成（真机端到端回读 id=2 由 TASK-0128 签收，prefer 透传生效）
- **优先级**：高
- **项目**：tools/french-learner
- **创建日期**：2026-12-10
- **完成日期**：2026-12-11

## 原始需求

用户：`先修 relay，改完重新发布`

## 需求分析

- **目标**：修复真机暴露的既有缺陷——`cloud_relay.py` 请求头转发白名单不含 `prefer`，SDK 的 `.insert().select()` 依赖 `prefer: return=representation` 让云端回传新行；该头被 relay 丢弃 → `POST dialogue_turns` 返回 201 空体 → 前端拿不到 turn id → 用户正常 UI 点「记录这句」后无法推进 step。修完重新发布上线。
- **改动点**（引用项目地图 `docs/project_content.md`）：
  - `tools/french-learner/deploy_workbuddy/backend/cloud_relay.py`：`_BASE_FORWARD_HEADERS` 加 `prefer`
  - `tools/french-learner/deploy_workbuddy/backend/test_cloud_relay_headers.py`：补 prefer 转发与隔离测试
  - 发布：同域 relay 属服务端代码，随站点重新发布（完整后端参数）
- **涉及数据**（引用数据地图 `docs/data_content.md`）：无数据文件变更；仅修复 HTTP 头转发行为。

## 方案（已确认）

> 用户上一轮选择「A 修 relay 加 prefer 转发」，本轮明确「先修 relay，改完重新发布」。

- **实现思路**：在 `_BASE_FORWARD_HEADERS` 白名单增加 `prefer`，使 SDK 数据库写操作的 `prefer: return=representation` 能透传到云 API，云端按规范回传新行 representation（含 id）。不碰鉴权逻辑：网关注入的 `authorization` 仍绝不透传，SDK token 仍只走自定义头重建。
- **改动点清单**：
  - `cloud_relay.py` 第 30 行白名单加 `prefer`（含注释同步）
  - `test_cloud_relay_headers.py` 补测试：prefer 被转发、auth 路径不泄漏 token、网关注入 authorization 仍不透传
  - 本地全量回归（relay 单测 + golden 58/58 + 配置契约 + 前端测试）
  - 重新发布（完整后端参数，domainPrefix=yaya-french，链接不变）
  - 线上核验：`/api/health`、prefer 头端到端生效（真机或等价验证）
- **风险与限制**：
  - `prefer` 是 SDK 标准头，加入白名单不引入注入面的新权限（值由 SDK 生成、非用户可控的自由文本透传到云 API 的 header 层，云端仍按 RLS 鉴权）。
  - 服务端代码需重新发布才生效；发布账号归属以站点发布版为准（云服务版白名单归属不同账号，本次不碰白名单）。
  - 真机闭环需要用户提供 OTP 验证码；若用户不方便，用等价验证（页内 SDK 查询回读 id）证明头已透传。
- **用户确认日期**：2026-12-10

## 子任务

- [x] 领号登记 + 写回计数器 + 独立提交（根 6f2802e）
- [x] 修改 `_BASE_FORWARD_HEADERS` 加 prefer + 注释同步
- [x] 补 relay head 测试（prefer 转发 + 鉴权隔离不回退，11/11）
- [x] 本地全量回归（relay 22 + VN 118 + golden 58/58 + 前端 199/199 + 哈希 LOCKED）
- [x] Git 提交（子 06de2e5 + 根 6f2802e/fd91389/d6c60eb）
- [x] 重新发布上线（完整后端参数，链接不变，health 1.0.0）
- [x] 线上核验 prefer 端到端：TASK-0128 真机 `verify=OK / insert=OK / 回读 id=2`，`.insert().select()` 拿到新行 id，prefer 头透传端到端生效
- [x] 收尾：经验已沉淀 lessons.md、抗重启脚本已落（子 45dea0d）、记忆已写，本轮任务卡归档

## 验收标准

> `[x]` 真机验收 / `[~]` 开发完成或自测通过待真机 / `[ ]` 未完成

- [x] 修后 `_forward_headers` 在 database/rest 路径输出含 `prefer: return=representation`（单测 `test_prefer_return_representation_is_forwarded` 通过）
- [x] 修后网关注入的 `authorization` 仍不透传、auth 路径 SDK token 头仍不泄漏（relay 单测 11/11，含 4 个 prefer 隔离用例）
- [x] 本地全量回归通过（relay 22 + VN 118 + golden 58/58 + 哈希 LOCKED 未变）
- [x] 重新发布成功、链接不变、`/api/health` = `1.0.0` 完整后端（2026-12-10，子仓库 06de2e5 / 领号 6f2802e）
- [x] 线上核验 prefer 端到端生效：TASK-0128 真机 `verify=OK / insert=OK / 回读 id=2`（页内 SDK `.insert().select()` 拿到新行 id），原频控/daemon 阻断已通过抗重启 OTP 脚本根治
- [x] 用户正常 UI 点「记录这句」后可推进 step：TASK-0128 回读 id 后由 TASK-0129/0133 真机跑通 step code=0 + enforce + trace 落库

## 剩余风险与重验方法（2026-12-10）

> 按用户要求「踩过的坑要么永久解决，要么变成可复用经验/剩余风险」。本项真机未验部分**非代码缺陷**，明确记录如下。

- **剩余风险 RR-1（真机 UI 端到端未验）**：用户正常 UI「记录这句 → 推进 step」链路尚未真机实测。prefer 透传正确性已由 11/11 单测（含鉴权隔离）+ 代码 diff + 发布后 health/代码特征一致证明；但「登录后写入 dialogue_turns 拿到新行 id」这一端到端点未实测。风险等级：低（根因单一、单测覆盖完整），但未闭环前不归档。
- **RR-1 成因（测试环境，非产品）**：① 本轮测试短时间发码 5+ 次，触发 relay_guard 小时级频控（1h≤5）——**最早一次发码满 1 小时后自动解除**；② agent-browser daemon 空闲重启清空 sessionStorage 的 verificationId，导致用户 3 次验证码作废。
- **已永久解决（不再复发）**：上述两坑已固化为抗重启脚本 `tools/french-learner/tests/e2e/otp_resilient.sh`（子仓库 45dea0d）——verificationId 落盘 data/cache（权限 600、用完即删）、验码单命令内完成、页内 SDK 请求绕开分享网关、只发一次码且命中 429 带 retry_after 退出不重试。经验同步写入 `docs/lessons.md`（根 fd91389）。后续任何 OTP 真机一律用此脚本，不再手工跨调用要码。
- **重验步骤（RR-1 闭环）**：频控冷却后，用户开窗口 → `export BASE_URL/SHARECODE/INVITED_EMAIL` → `bash otp_resilient.sh send`（发一次码、凭证落盘）→ 用户提供验证码 → `bash otp_resilient.sh verify <OTP_CODE>`（单次命令内验码+写入回读 id，输出 `✅ 端到端通过` 即闭环）→ `close`。闭环后本任务归档、勾 `[x]`。

## 变更记录

- 2026-12-10 创建并领号；根因来自 TASK-0125 真机验收暴露，确认为 relay 既有缺陷（git 证实 P5/P7 未碰该文件）。
- 2026-12-10 修复+回归+发布完成；真机受发码频控阻断，按要求转为剩余风险 RR-1 + 抗重启脚本 + lessons 经验，任务保持待真机验收。
- 2026-12-11 RR-1 闭环：TASK-0128 真机回读 id=2 证明 prefer 透传端到端生效，本任务两处 `[~]` 改 `[x]` 并归档。
