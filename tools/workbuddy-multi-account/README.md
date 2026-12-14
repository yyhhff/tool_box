# WorkBuddy 多账号管理工具

支持多账号同时登录、自动签到、聊天记录合并与迁移的 WorkBuddy 管理工具。

## 功能特性

### P0 核心功能
- ✅ **多账号管理**
  - 扫码登录多个账号
  - 账号状态监控（在线/离线/登录过期）
  - 账号切换（设为客户端登录，自动重启客户端）
  - 账号删除（清 DB 行 + 凭据快照 + 关联签到/聊天记录，二次确认）

- ✅ **自动签到**
  - 定时任务（每天固定时间）
  - 签到任务列表（每日签到 + 成长中心）
  - 签到结果记录

- ✅ **签到结果可视化**
  - 成功/失败统计
  - 每日积分变化
  - 签到历史记录

### P1 重要功能
- ✅ **聊天记录存储**
  - 每个账号独立存储
  - 历史记录查询

- ✅ **聊天记录合并**
  - 一键合并所有账号的聊天记录到当前账号
  - 按联系人筛选
  - 按时间范围筛选

### P2 增强功能
- ✅ **自动迁移**（v1.4.0，TASK-0037）
  - 切换账号时把源账号的**客户端任务列表**复制合并到目标账号（源保留）
  - 按任务 id 去重，同 id 以 `lastActivityAt`/`updatedAt` 较新的快照为准覆盖，避免副本堆积
  - 写前自动备份 + 原子替换 + 失败回滚，只动目标 uid，不污染其他账号
  - 可配置开关（每账号 `auto_merge`）

- ✅ **账号池可视化**
  - 当前活跃账号高亮
  - 积分统计
  - Token 统计

## 技术栈

- **后端**：FastAPI + Python 3.11+
- **前端**：Next.js 14 + React + TailwindCSS（待开发）
- **数据库**：SQLite
- **任务调度**：APScheduler
- **HTTP 客户端**：urllib（标准库，零额外依赖）

## 真实协议说明（v1.2.0 起）

服务层已接入 WorkBuddy 真实协议（接口路径与判定来自 [88lin/workbuddy-auto-signin](https://github.com/88lin/workbuddy-auto-signin) 实测代码）：

| 项目 | 值 |
|------|-----|
| 端点 | `https://copilot.tencent.com`（凭据文件 `auth.endpoint` 优先） |
| 认证 | `Authorization: Bearer <accessToken>` |
| 凭据来源 | `%LOCALAPPDATA%\CodeBuddyExtension\Data\Public\auth\workbuddy-desktop.info` |
| 签到接口 | `POST /v2/billing/meter/checkin-activity-status` + `POST /v2/billing/meter/daily-checkin` |
| 成长中心 | `/v2/activity/growth/`（tasks / claim / streak / redeem / lottery / buddy ...） |

**多账号机制（切号不用反复扫码的关键）**：
- WorkBuddy 桌面端同一时刻只保存一个账号的登录态
- "添加账号" = 客户端当前登录账号的凭据文件**原样复制为快照**（bind）
- 运行时各账号用各自快照请求，互不影响，也不打扰客户端当前登录
- 添加另一个账号：客户端切换登录后再调一次 `POST /api/accounts/login`
- 快照失效：客户端重新登录该账号后调 `POST /api/accounts/{id}/refresh`

**前置条件**：需本机安装并登录 WorkBuddy 桌面端（凭据文件存在）。未登录时：
- `POST /api/accounts/login` 返回 503 + 已探测路径列表
- `POST /api/checkin/start` 返回 422 + 缺凭据原因
- token 为客户端加密串时返回 422（AUTH_ENCRYPTED，需客户端重新登录落盘明文）

**加密凭据解密的运行时定位（v1.7.0 / TASK-0104）**：客户端 5.12+ 把顶层 `WorkBuddy.exe` 改成了启动壳（只打印 activation-log 后 fork 子进程，不执行内联 JS），真正的 Electron 二进制在 `versions/<ver>/WorkBuddy-app.exe`。`find_runtime()` 按用途区分：
- 解密助手（`decrypt_token` / `probe`）：优先 `versions/*/WorkBuddy-app.exe`（按版本号降序取最新），旧版单体 `WorkBuddy.exe` 兜底
- 重启客户端 UI（`account_service.activate`）：优先顶层启动壳，保留其激活/更新逻辑（`find_runtime(for_launch=True)`）
- `WORKBUDDY_EXE` 环境变量始终最高优先，可用于 pinpoint 指定（如客户端换安装位时）
- 若报 `HELPER_PROTOCOL`（"客户端凭据助手返回无效结果"），先用 `python -c "from services import auth_helper; print(auth_helper.find_runtime(), auth_helper.probe())"` 自检；多半是客户端又改了目录布局，用 `WORKBUDDY_EXE` 指向真正 Electron 二进制即可

## 安装

### 1. 安装依赖

```bash
cd tools/workbuddy-multi-account
pip install -r requirements.txt
```

### 2. 初始化数据库

首次运行时会自动初始化数据库。

## 使用方法

### 一键启动（推荐）

双击 `start.bat`：清理本工具的旧实例 → 检查依赖 → 启动服务 → **校验服务身份后自动在默认浏览器打开自己的管理面板**。默认地址 **http://127.0.0.1:8010**，占用时在本工具专属段 8011–8029 内顺延，窗口会打印实际端口。

> **端口与"开错服务"的根治（v1.6.0 / TASK-0052）**：以前是 bat 用 `netstat` 猜端口再从 8000 回退，和呀呀法语（8000/8001）撞车，浏览器靠猜出来的端口打开，经常开成法语页或旧版 JSON。现在改为：
> 1. 服务进程**自己 `bind`+`listen`**，成功后才把真实端口写进事实文件 `data/cache/workbuddy-multi-account/port.json`（含 `service` / `port` / `pid` / `url`）；不存在"探测通过后被别人抢走"的竞态。
> 2. `open_browser.ps1` 只读这个文件，并请求 `/health` **校验 `service == "workbuddy-multi-account"`**；校验失败宁可不开浏览器，也绝不打开别的工具页面。注册表失效（进程被强杀残留）时同样拒绝，等新服务覆写。
> 3. `cleanup_old_service.ps1` 按注册表 pid + 历史端口段 8000–8029（含旧的 8000/8001/8002 残留）定位旧实例，只停命令行含 `server.py`/`server:app` 且**不是** `app:app` / `asr_service` / `french-learner`（法语主服务与 ASR，后者也用 `server.py`）的进程，查不到命令行的僵尸一律跳过，绝不误杀客户端或其他工具；停掉后清除失效注册表。
> 4. 想固定端口：设 `WORKBUDDY_MA_PORT=8010`，此时为严格模式——被占用直接报错退出，不静默换端口，也不会污染注册表。

> 不想自动弹浏览器：启动前设 `MULTIACCT_NO_BROWSER=1`（当前 cmd 窗口执行 `set MULTIACCT_NO_BROWSER=1` 后再双击，或用 `set MULTIACCT_NO_BROWSER=1 && start.bat`）。自动打开最多等 60 秒，超时跳过、不影响服务运行。

> 服务以单进程运行（`reload=False`），避免热重载 spawn 子进程、kill 父进程时残留占住端口形成僵尸。8000 上历史遗留的僵尸进程不再影响本工具（已换专属段绕开，只能重启机器清除）。

### 管理面板功能（v1.3.0）

- **账号池**：账号卡片（状态徽章：在线/需重登/离线/无凭据，显示 uid）、添加账号（bind）、刷新凭据、探测状态、设为客户端登录、删除账号、每号「每日自动签到」与「切号自动迁移任务列表」开关；切号/删除均防重复点击
- **签到中心**：30 天统计卡（成功/失败/总积分/账号数）、一键全部签到、签到记录明细表
- **聊天记录**：一键合并（目标账号 + 来源多选，按 会话ID+消息ID 去重）、消息查询

### 命令行启动

```bash
python server.py        # 默认 http://127.0.0.1:8010，实际端口见 port.json
```

### API 文档

访问 `http://127.0.0.1:8010/docs` 查看 API 文档（若 8010 被占，以 `port.json` 里的端口为准）。

### 主要 API 端点

#### 账号管理

- `POST /api/accounts/login` - 扫码登录账号
- `POST /api/accounts/switch` - 切换账号
- `POST /api/accounts/{account_id}/activate` - 设为客户端登录（重启客户端 + 可选任务迁移）
- `DELETE /api/accounts/{account_id}` - 删除账号（含凭据快照与关联记录，不可恢复）
- `POST /api/accounts/{account_id}/verify-snapshot` - 只读校验迁移的任务是否仍在本地快照（body: `{"ids": [...]}`）
- `GET /api/accounts/list` - 获取账号列表
- `GET /api/accounts/{account_id}/status` - 获取账号状态

#### 签到管理

- `POST /api/checkin/start` - 开始签到
- `GET /api/checkin/records` - 获取签到记录
- `GET /api/checkin/stats` - 获取签到统计
- `GET /api/checkin/tasks` - 获取签到任务列表

#### 聊天记录管理

- `GET /api/chat/messages` - 获取聊天记录
- `POST /api/chat/merge` - 合并聊天记录
- `GET /api/chat/history/{account_id}` - 获取聊天历史统计

## 切号任务列表迁移（v1.4.0）

WorkBuddy 客户端的「任务列表」（侧边栏会话）并不在本工具的数据库里，而在客户端私有目录：

- 任务列表快照：`~/.workbuddy/<uid>/sidebar-list-snapshot.json`（客户端 UI 直接渲染其 `items`）
- 会话记录：`~/.workbuddy/workbuddy.db` 的 `sessions` 表（按 `user_id` 隔离）
- 工具账号 ↔ uid 映射：凭据快照 `credentials/<account_id>.info` 的 `account.uid`（bind 时已解析写入，白名单读取，**从不解析 token**）

`POST /api/accounts/{id}/activate` 在目标账号开启 `auto_merge` 时，会在写回凭据、重启客户端前完成迁移：

1. 读客户端当前登录 uid → 找到对应工具账号的凭据快照（源）
2. 读源/目标两份快照，按任务 `id` 去重合并；同 id 取 `lastActivityAt`/`updatedAt` 更新者覆盖
3. 备份两份快照与 `workbuddy.db`（含 `-wal`/`-shm`）到 `data/cache/workbuddy-multi-account/snapshots/<时间戳>/`
4. 原子替换目标快照（`os.replace`），并 `UPDATE sessions SET user_id=目标` （限定 `user_id=源 AND id IN 任务集`，防串号）
5. 重启客户端；响应带 `task_migration` 摘要（attempted/ok/stats/error）

**安全边界**：源账号数据只读不改；只用白名单字段（uid/id/title/state/时间/space），任一异常回滚且不破坏目标文件。

**已知限制（v1.6.1 / TASK-0056）**：反编译客户端 `app.asar` 确认，本地 `sidebar-list-snapshot.json` 只是 seed（以 `wb:sidebar:seed` 事件注入并标记 `stale: true`），侧边栏权威列表来自云端 `GET /v2/as/conversations/`，启动后会覆盖 seed；客户端 `updateConversation` 只支持 title/visibility/status/extraInfo/expertId/locale，**没有改会话归属的接口**。因此本功能只能保证"本地快照已合并"，无法把云端会话从一个账号迁到另一个账号，也不保证迁移结果在客户端侧边栏持久可见。切号后工具延迟 6 秒只读校验：若迁移的任务已不在快照中，面板明确提示「客户端已从云端恢复列表，本次迁移仅本地生效（X/Y 条未保留）」，不再假装迁移已持久化。

**进程与写锁约束（v1.7.1 / TASK-0107）**：客户端 5.12+ 会同时存在顶层启动壳 `WorkBuddy.exe` 与版本目录真二进制 `WorkBuddy-app.exe`（实测 6 个进程）。切号必须先确认**全部**退出再动 `~/.workbuddy/workbuddy.db`（WAL 模式），否则 `sessions.user_id` 写入会被锁挡下。`activate_account` 在 `stop_client()` 返回 False 时直接跳过迁移；会话写入一旦失败，已写好的目标快照会回滚，`ok=False` 并带 `error`，面板显示"原数据未改动"。迁移摘要里的 `sessions_updated` 是实际改动行数，可用于判断会话归属是否同步。

## 切号凭据写回（v1.5.0）

迁移完成后才写回凭据并重启客户端。客户端自身原子写 `.info` 时也用固定名 `workbuddy-desktop.info.tmp`，两边撞名会报 `[Errno 13] Permission denied`（表现为"任务迁移成功但切换失败"）。实现要点：

- 临时名用 `<auth>.<pid>.<random>.tmp`，不与客户端 `.tmp` 或历史残留锁撞名；
- 写回失败退避重试 5 次，每次清理临时文件；仍失败返回明确错误；
- `taskkill` 结果记录日志，kill 后轮询最多 5 秒等客户端退出，不再静默失败；
- 写回后读回比对字节，确认无误才重启客户端。

删除账号只动工具自身数据（DB 行 / `credentials/<id>.info` / 关联 `chat_messages`、`checkin_records`），不改客户端当前登录态与客户端私有任务/会话；不可恢复，前端有二次确认。

### 验证步骤

```bash
# 1. 单元与逻辑测试
python -m unittest discover -s tools/workbuddy-multi-account/tests -v

# 2. dry-run 只读预演（不改客户端任何文件，总指挥已实现）
#    在 Python shell 中：
#    from services.task_snapshot_service import dry_run
#    print(dry_run("credentials/<源账号>.info", "<目标uid>"))
#    期望：will_add / will_update / final_count 合理，且两次快照文件字节不变

# 3. 真机（需客户端可重启）
#    面板把目标账号 auto_merge 打开 → 点「设为客户端登录」
#    检查响应 task_migration.ok=true，新增/更新条数 > 0
#    核对 ~/.workbuddy/<目标uid>/sidebar-list-snapshot.json 的 items 含源任务且无重复 id
#    客户端侧边栏目视确认；源 uid 快照未变化
#    失败时从 data/cache/workbuddy-multi-account/snapshots/<时间戳>/ 回滚

# 4. 端口/开错服务根治验证（TASK-0052）
python -m unittest tests.test_port_registry -v
#    启动后看 data\cache\workbuddy-multi-account\port.json 的 service/port/pid
#    curl http://127.0.0.1:<port>/health 必须含 "service":"workbuddy-multi-account"
#    同端口再启一个实例（设 WORKBUDDY_MA_PORT=<port>）应立刻退出且注册表 pid 不变
#    强杀服务后执行 open_browser.ps1 -DryRun：应拒绝开浏览器并返回 exit 1
```

## 项目结构

```
workbuddy-multi-account/
├── api/                    # API 路由
│   ├── accounts.py         # 账号管理路由
│   ├── checkin.py          # 签到管理路由
│   └── chat.py             # 聊天记录管理路由
├── services/               # 服务层
│   ├── account_service.py        # 账号服务（扫码登录/状态检查/切号）
│   ├── checkin_service.py        # 签到服务（自动签到）
│   ├── task_snapshot_service.py  # 切号任务快照迁移（TASK-0037）
│   ├── port_registry.py          # 端口事实文件与 bind-first（TASK-0052）
│   └── scheduler.py              # 定时任务调度器
├── tests/                  # unittest 单测（TASK-0037 / 0045 / 0052）
│   ├── test_task_snapshot.py
│   ├── test_account_service.py
│   └── test_port_registry.py
├── models.py               # 数据库模型
├── config.py               # 配置文件
├── server.py               # FastAPI 主文件
├── requirements.txt        # Python 依赖
└── README.md               # 本文件
```

## 数据库结构

### accounts（账号表）
- `id` - 账号 ID
- `name` - 账号名称
- `status` - 状态（online/offline/login_required）
- `last_active_time` - 最后活跃时间
- `auto_checkin` - 是否自动签到
- `auto_merge` - 是否自动迁移任务列表
- `uid` - 客户端用户 uid（bind 时从凭据快照 account.uid 解析）
- `merged_from` - 合并来源账号

### chat_messages（聊天消息表）
- `id` - 消息 ID
- `account_id` - 所属账号
- `chat_id` - 会话 ID
- `message_id` - 消息 ID
- `sender` - 发送者
- `content` - 消息内容
- `timestamp` - 发送时间

### checkin_records（签到记录表）
- `id` - 记录 ID
- `account_id` - 账号 ID
- `checkin_time` - 签到时间
- `points` - 获得积分
- `status` - 状态（success/failed）
- `task_type` - 任务类型
- `task_id` - 任务 ID

### settings（系统配置表）
- `key` - 配置键
- `value` - 配置值

## 开发计划

### Phase 1：基础架构搭建（已完成）
- ✅ 创建项目目录结构
- ✅ 初始化 FastAPI 后端
- ✅ 配置 SQLite 数据库
- ✅ 创建数据库模型
- ✅ 创建基础路由和 API

### Phase 2：账号管理模块（已完成）
- ✅ 实现扫码登录 API 调用
- ✅ 实现账号切换 API
- ✅ 实现账号状态监控（每 5 分钟）
- ✅ 实现账号服务层（account_service.py）
- ⏳ 前端账号列表页面（待开发）

### Phase 3：自动签到模块（后端已完成）
- ✅ 集成 workbuddy-auto-signin 核心逻辑（checkin_service.py）
- ✅ 实现定时任务调度（每天 9:00）
- ✅ 实现签到记录存储
- ⏳ 前端签到统计页面（待开发）

### Phase 4：聊天记录管理（API 已完成）
- ✅ 实现聊天记录存储 API
- ✅ 实现历史记录查询 API
- ✅ 实现聊天记录合并 API
- ⏳ 前端聊天记录页面（待开发）

## 参考资料

- [workbuddy-manager](https://github.com/ithtelab/workbuddy-manager) - 账号池管理控制台
- [workbuddy-auto-signin](https://github.com/88lin/workbuddy-auto-signin) - 自动签到工具
- [workbuddy2api-panel](https://github.com/linguo2625469/workbuddy2api-panel) - 多账号网关

## 许可证

MIT License

## 更新日志

### v1.7.2 (2026-12-14)
- ✅ 切号迁移改为**共享可见**（TASK-0152）：会话归属写入从"移动给目标账号"（`user_id=目标`，源账号丢失）改为"共享"（`user_id=''`）——客户端 5.13+ 侧栏查询 `transport='local' AND (user_id=? OR user_id='')`，空归属对所有账号可见，两个账号都能在侧栏看到同一批被迁移的任务
- ✅ 根因实证（推翻 TASK-0056「纯云端覆盖」一刀切结论）：5.13.1 的 `app.asar` 中 `main/node.js visibleRows()` 表明侧栏权威列表**读本地 sqlite `sessions` 表**，HTTP 仅 fallback；94 组历史备份的 `sessions.user_id` 成对镜像翻转证实迁移一直在工作（用户"之前可以"属实），UI 空白是"最后一次切号把任务搬回主账号"的状态问题
- ✅ `copy_sessions_user_id()` 新增 `shared` 参数（默认 False 兼容旧三参调用），`migrate_tasks()` 内部传 `shared=True`；防串号 `WHERE user_id=src`、失败抛异常回滚快照、循环外一次性 commit 均保留（TASK-0107 教训）
- ✅ 单测 56/56 通过（新增 9 例：写入空归属/两侧栏可见/防串号/幂等/失败回滚/默认移动兼容/migrate 走共享模式）；4 模块编译通过
- ⚠️ **已知限制**：`user_id=''` 全局可见，所有账号（含未来新增账号）都能看到共享任务；一旦共享不可单账号隐藏（需改代码+回修数据）。真机切号未做（需用户安排停机窗口），本轮只改代码、未写客户端私有数据、未切号

### v1.7.1 (2026-12-07)
- ✅ 根治"快照写了、会话归属没改"（TASK-0107）：5.12+ 顶层 `WorkBuddy.exe` 只是启动壳，真进程 `WorkBuddy-app.exe` 仍持有 `workbuddy.db` 的 WAL 写锁；`stop_client()` 原先只 kill 前者，导致 `copy_sessions_user_id()` 的 `OperationalError` 被吞成 0，快照却已落盘并报 `ok=True`
- ✅ 进程名单收口到 `auth_helper.client_process_names()`（find_runtime 真实解析结果 + 已知名称兜底），kill / 启动 / 解密共用同一事实源；`stop_client()` 覆盖双进程名并轮询确认全部退出
- ✅ 客户端未完全退出时**跳过迁移**（`reason: CLIENT_NOT_STOPPED`）；会话库写入异常改为向上抛出，由 `migrate_tasks()` 回滚目标快照并返回 `ok=False`；迁移摘要新增 `sessions_updated`，面板显示归属条数与跳过原因
- ✅ 单测 47/47 通过（新增 8 例：进程名覆盖/退出判定/跳过迁移/失败回滚/异常不吞）；**已知限制**：TASK-0056 的云端覆盖结论不变，本修复只保证本地快照与会话库一致，不承诺侧边栏持久可见
- ⚠️ 本次只改代码，**未回写客户端私有快照/会话库、未真机切号、未重启 8010 服务**；改动需重启服务后生效

### v1.7.0 (2026-12-06)
- ✅ 修复客户端 5.12.3 升级后凭据助手 HELPER_PROTOCOL（TASK-0104）：`find_runtime()` 按用途区分——解密优先 `versions/*/WorkBuddy-app.exe`（真 Electron 二进制），重启 UI 仍走顶层启动壳；`WORKBUDDY_EXE` 最高优先
- ✅ 运行时实测：`find_runtime()` 定位真二进制、`probe()` 返回 electron 37.10.3、真实凭据 `decrypt_token()` 与 `load_session()` 全通（明文不落盘）；单测 39/39 通过（新增 test_auth_helper.py 9 例）

### v1.6.1 (2026-11-20)
- ✅ 任务迁移诚实降级（TASK-0056）：迁移记录 task_ids，新增只读 `POST /api/accounts/{id}/verify-snapshot`，切号后延迟校验并在被云端覆盖时明确提示
- ✅ 面板切号确认文案补充"迁移仅本地快照"限制；README 写明客户端 seed→云端覆盖机制与接口能力边界
- ✅ 单测 31/31 通过（新增校验只读/覆盖检出/task_ids 返回 3 例）

### v1.6.0 (2026-11-20)
- ✅ 根治端口漂移与"自动打开另一个服务"（TASK-0052）：专属端口段 8010–8029；服务自己 bind 成功后写 `port.json`，不再由 bat 猜端口
- ✅ `/health` 增加 `service`/`port` 身份字段；浏览器 helper 校验身份通过才打开，stale 注册表或别的服务一律不开
- ✅ 清理脚本按注册表 pid + 端口段定位，只停本工具进程并清除失效注册表，避开法语服务与 WorkBuddy 客户端
- ✅ 手动端口改严格模式（占用即失败）；单测 28/28 通过；start.bat 端到端实测浏览器打开 8010 正确面板

### v1.5.0 (2026-11-19)
- ✅ 修切号凭据写回 `[Errno 13] Permission denied`（TASK-0045）：唯一临时名 + 5 次退避重试 + 写回字节校验 + taskkill 日志与退出轮询
- ✅ 新增账号删除：`DELETE /api/accounts/{id}` + 面板「删除」按钮（二次确认、防重复点击），清 DB 行/凭据快照/关联记录
- ✅ 单测 18/18 通过（新增写回重试/临时名清理/删除隔离 5 例）；清理 6 个无凭据测试账号，保留 my-work / my-second

### v1.4.0 (2026-11-19)
- ✅ 切号任务列表迁移（TASK-0037）：接管客户端 `sidebar-list-snapshot.json`，源→目标按 id 去重、最新快照覆盖
- ✅ uid 映射从凭据快照 `account.uid` 白名单解析（不碰 token）；Account 表新增 uid 列（轻量迁移）
- ✅ 写前备份 + 原子替换 + 失败回滚；sessions 表按 (user_id, id) 精确 UPDATE 防串号
- ✅ activate 响应带 task_migration 摘要；前端显示 uid 与迁移结果；unittest 覆盖解析/去重/备份/幂等/串号隔离

### v1.3.0 (2026-11-19)
- ✅ Web 管理面板（static/index.html 单文件，FastAPI 静态托管，零构建链）
- ✅ 三 Tab：账号池 / 签到中心 / 聊天记录
- ✅ 新增 PATCH /api/accounts/{id}（auto_checkin / auto_merge / name 设置）
- ✅ start.bat 一键启动（依赖自检 + 自动安装）

### v1.2.0 (2026-11-19)
- ✅ 接入真实 WorkBuddy 协议（copilot.tencent.com，Bearer 认证）
- ✅ 新增 workbuddy_client.py：凭据发现/读取重试/快照复制/HTTP 封装
- ✅ 多账号改为官方级凭据快照机制（bind / refresh）
- ✅ 真实签到链路：状态查询 + 每日签到（已签到幂等）+ 成长中心任务领取
- ✅ 定时签到与状态监控改走真实 API
- ✅ Account 表新增 credential_path（轻量迁移）
- ✅ 单测 21/21 + 服务器级冒烟通过

### v1.1.0 (2026-11-18)
- ✅ 完成账号服务层（扫码登录/状态检查/Token 刷新）
- ✅ 完成签到服务层（每日签到/成长任务/领取奖励）
- ✅ 完成定时任务调度器（每天 9:00 签到 + 每 5 分钟状态监控）
- ✅ API 路由接入服务层

### v1.0.0 (2026-11-18)
- 初始版本发布
- 实现基础 API 路由
- 实现数据库模型
