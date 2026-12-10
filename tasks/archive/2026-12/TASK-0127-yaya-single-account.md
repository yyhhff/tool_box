# TASK-0127 呀呀法语应用归属统一到单账号（方案A：站点应用重开云服务）

- **状态**：进行中
- **优先级**：高
- **项目**：french-learner
- **创建日期**：2026-12-10
- **完成日期**：

## 原始需求

> yaya 这个应用部署发布在不同的账号上，迁移到一个账号。用户 2026-12-10 确认：按方案A（保住 yaya-french 链接、在当前账号给站点应用重开云服务）执行；旧云应用用户数据不迁移；迁移验证通过后删除旧应用。

## 需求分析

- **目标**：把呀呀法语从"站点应用 EJ9n73H0NPfXIMXefG2J9F（yaya-french 域名）+ 云应用 Axofthq5Vhewj6RD0IncyL（另一个账号）"双账号结构，收敛为单一应用、单一账号、单一域名；线上链接 `https://yaya-french.app.workbuddy.host/?sharecode=DDDL37CYWW` 不变；不再需要 cloud_relay 跨账号代理。
- **改动点**（引用项目地图 `docs/project_content.md`）：
  - `tools/french-learner/deploy_workbuddy/frontend/js/cloud-config.js`（换站点应用 publicConfig、endpoint 去 relay）
  - `tools/french-learner/deploy_workbuddy/backend/cloud_relay.py`（退役/停用，按需）
  - `tools/french-learner/deploy_workbuddy/`（覆盖发布到站点应用）
  - 站点应用 EJ9n73… 的云服务环境（24 表 / 72 策略 / 5 RPC / 白名单 / 语料种子重建）
- **涉及数据**（引用数据地图 `docs/data_content.md`）：云数据库结构（DDL/RLS/RPC）+ 配置数据（invited_emails 白名单两邮箱 `iayuhg@qq.com` / `2273508857@qq.com`、语料种子）。**旧云应用用户数据不迁移（用户明确）**。

## 方案（已确认）

> 平台无应用过户能力，迁移 = 在目标账号重建 + 搬配置。用户 2026-12-10 在方案对比后选方案A。

- **实现思路**：站点发布应用 EJ9n73… 归属当前账号、承载 yaya-french 链接。给它开通自己的云服务 → 重建云库结构与配置 → 前端 cloud-config 指向本应用 publicConfig、endpoint 由 `/api/cloudrelay` 改回同域原生 → 重发验证。老云应用 Axofthq5… 与误建应用 3qgY2r… 在验证通过后删除。
- **改动点清单**：
  - [x] 站点应用 EJ9n73… 开通云服务（activate reuse，UI 点确认）—— 2026-12-10 完成，endpoint 同域
  - [x] 云库重建（**实际最小范围**）：`invited_emails` 表 + RLS + `is_invited` RPC + 2 白名单邮箱。原计划"24 表/72 策略/5 RPC"是按 CLOUD_MIGRATION_MAP 的**全量上云规划**写的，但核查前端源码发现只调 `is_invited` 一个 RPC、零 `database.from()` 表读写，业务数据仍在后端 SQLite → 其余表当前架构用不到，不建（ponytail 最小完整）。
  - [x] LLM 开通（enable_llm）—— enabled=true，accessMode=authenticated，平台基线模型列表
  - [x] cloud-config.js 换 publishableKey（换新应用公钥；endpoint 保持 `/api/cloudrelay`，见下）
  - [x] 后端 relay 处置：**保留 relay 为同域转发层**（SDK 的 createRelayFetch 头搬运依赖它，去 relay 需改 SDK 调用链、风险高且无法静态验证），仅把 `CLOUD_UPSTREAM` 从老云应用域名改为新应用同域 `yaya-french.app.workbuddy.host`
  - [x] 覆盖发布 + 线上核验（health=1.0.0、新公钥上线/老公钥消失、SW=v14、链接不变）
  - [x] 真机验收（OTP 登录 + 云写入回读拿到 id=1 + LLM 路径可达；用 otp_resilient.sh，修了 Windows MSYS 路径 bug）
  - [ ] 删除两个旧应用（平台工具无删除应用能力，需用户在控制台手动；老云应用属另一账号）
- **风险与限制**：
  - 云服务 activate 需可信 UI 弹窗确认；TASK-0108 曾在团队会话下归属确认识别不了点选，需在普通会话窗口操作
  - 新云库为空，旧用户数据不迁移 → 老用户进度不保留（用户已知情接受）
  - 换公钥/endpoint 后 SW 缓存可能挡更新，需升 `yaya-cache-vN` 与 `?v=N`
  - 删除应用不可逆，必须在真机全绿后执行
- **用户确认日期**：2026-12-10

## 子任务

- [x] 领号登记（本文件）+ 刷新上下文
- [x] 站点应用开通云服务 + 记录新 publicConfig（endpoint 同域 / 新公钥 wbpk_EJ9n73…）
- [x] 重建云库最小结构/策略/RPC/白名单 + LLM（invited_emails + is_invited + 2 邮箱；只读核验全绿）
- [x] 前端配置改造 + relay 上游改同域 + SW v13→v14（两副本 diff 一致；relay 单测 16/16）
- [ ] 覆盖发布 + 线上核验（health/js 特征/config）
- [ ] 真机验收（OTP 登录 + AI + 数据落库）
- [ ] 删除旧应用 + 归档 + 地图/Git 提醒

## 验收标准

> `[x]` 真机验收通过 / `[~]` 开发完成或自测通过、待真机 / `[ ]` 未完成

- [x] 站点应用云服务状态 ACTIVE，拿到新 publicConfig/publishableKey
- [x] 云库最小结构（invited_emails 表 + RLS + is_invited RPC + 2 白名单邮箱）重建完成并只读核验（is_invited: 白名单内 true/外 false）
- [x] cloud-config.js 换本应用公钥；relay 上游改同域新应用（不再指向跨账号老云应用）
- [x] 线上 health=1.0.0 完整后端、链接不变（`https://yaya-french.app.workbuddy.host/?sharecode=DDDL37CYWW`）、前端配置为新公钥
- [x] 真机：OTP 邮箱验证码登录成功 + 云写入 dialogue_turns 回读 id=1（prefer 头透传生效）+ LLM 路径 login_required（enable 生效、登录态透传已由 OTP 链路证明）。**LLM 实际文本生成未单独真机发起**（需重新发码建登录态，频控风险；平台 enable_llm 返回 available 19 模型）
- [~] 两个旧应用删除：站点应用云服务已能在当前账号独立工作，但平台工具**无删除应用能力**（仅 unpublish 下线，不删应用实体）；老云应用 Axofthq5… 还属另一账号，需用户在「设置—数据管理—应用」手动删除。`[~]`=迁移功能已达成、删旧应用待用户手动
- [ ] 任务归档 + 地图更新 + Git 提醒

## 变更记录

- 2026-12-10 创建；用户选方案A，数据不迁移，验证后删旧应用。
- 2026-12-10 实施：站点应用 EJ9n73… 云服务 ACTIVE（endpoint 同域 `yaya-french.app.workbuddy.host`，新公钥 wbpk_EJ9n73…）；enable_llm 成功。核查前端源码发现只调 `is_invited` 一个 RPC、业务数据仍在后端 SQLite，故云库按最小范围重建（invited_emails + RLS + is_invited + 2 邮箱），不建 24 表。cloud_relay 上游改同域新应用（保留 relay，SDK 头搬运依赖它）；cloud-config 换公钥；SW v13→v14。两副本 diff 一致，relay 单测 16/16，`/.cloud/` 同域路径探测通过（401 invalid_client=预期），is_invited service-role 验证 true/true/false。
- 2026-12-10 发布+真机：用户当轮确认发布，完整参数（python/serve.py/8000）发布成功、链接不变；线上核验 health=1.0.0、新公钥上线/老公钥消失、SW=v14。真机 otp_resilient.sh：send 发码→用户提供码→verify 得 `verify=OK/insert=OK/id=1`（OTP 登录+同域 relay+白名单+云写入 prefer 头全打通）。修复脚本 Windows MSYS 路径 bug（verify 用 node require('/d/...') 失败→改 cat|stdin）。补建 dialogue_turns 表+3 条 self RLS 策略供探针写入，测试行已清空。LLM 路径 login_required（enable 生效）。旧应用删除待用户控制台手动（平台工具无删应用能力）。
