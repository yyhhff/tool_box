# 闲鱼客服机器人（goofish-cli 版）

只做**客服自动回复**：收到买家消息后按 `replies.json` 的关键词话术自动回复。收 PDF、上传到翻译工具、回传结果仍由你人工完成。

## 为什么从 DOM 轮询换成 goofish-cli

旧版 `bot_dom_legacy.py` 用 Playwright 轮询闲鱼网页并抓消息气泡，页面一改版就失效。现在改为调用 [goofish-cli](https://github.com/fancyboi999/goofish-cli) 的 WebSocket 长连接：

- `goofish message watch` 把消息以 JSONL 事件流输出到 stdout
- `goofish message send <cid> <toid> --text ...` 发回复
- `goofish auth status` / `auth login --qr` 管登录态
- goofish-cli 自带账号级限流、媒体限流和 RGV587 风控熔断

登录态保存在 `C:\Users\<你>\.goofish-cli\cookies.json`，机器人目录不存 Cookie。

## 要不要 fork 原项目

**建议 fork，但不是运行前提。**

| 情况 | 是否需要 fork |
|---|---|
| 只是想让机器人跑起来 | 不需要，`pip install goofish-cli` 即可 |
| 怕原项目删库/停更/改 License | 建议 fork 作快照 |
| 想改消息解析、加自己的回复规则或补丁 | 建议 fork 后从 fork 安装 |
| 商业使用 | Apache-2.0 允许；fork 只是保险，不是授权前提 |

本机器人通过 `config.json` 的 `cli_path` 调用任意一份 goofish-cli，因此 fork 后既可以继续用 PyPI 版本，也可以切换到你自己的 fork 安装。

fork 步骤（在浏览器打开原仓库，点右上角 Fork，然后在本机执行）：

```bash
git -c http.schannelCheckRevoke=false clone https://github.com/<你的GitHub用户名>/goofish-cli.git
cd goofish-cli
python -m venv .venv
.venv\Scripts\pip install -e .
```

切换 `config.json`：

```json
{
  "cli_path": "D:/code/tool_box/<你的目录>/goofish-cli/.venv/Scripts/goofish.exe"
}
```

如果只是做快照，不打算改代码，在 GitHub 网页点一次 Fork 就够了，本机仍用 PyPI 版本。

## 安装与登录

依赖已装在当前 venv：

```text
D:/code/tool_box/data/cache/pdf2zh-next-venv/Scripts/goofish.exe
```

首次登录（机器人也会在检测到未登录时自动拉起）：

```bash
D:/code/tool_box/data/cache/pdf2zh-next-venv/Scripts/goofish.exe auth login --qr --qr-timeout 300
```

检查登录态：

```bash
D:/code/tool_box/data/cache/pdf2zh-next-venv/Scripts/goofish.exe auth status --format json
```

返回 `valid: true` 即可。

## 本地 Web 控制台（推荐）

双击 `start_webui.bat`，然后打开：

```text
http://127.0.0.1:8765
```

控制台只绑定本机 `127.0.0.1`，不对外暴露。可以：

- 看机器人进程状态、登录态、dry_run、冷却与次数上限
- 实时查看 `bot.log` 和 `goofish_watch.log`
- 一键启动 / 停止机器人
- 勾选或取消 dry_run
- 直接编辑并保存 `replies.json` 话术

修改 dry_run 或话术后需要重启机器人才能生效。

> 进程检测只匹配 Python 进程，不会把在编辑器里打开的 `bot.py` 误判为运行中。

## 命令行启动

先保持 `config.json` 中：

```json
"dry_run": true
```

然后双击 `start.bat`，或执行：

```bash
D:/code/tool_box/data/cache/pdf2zh-next-venv/Scripts/python.exe D:/code/tool_box/tools/xianyu-bot/bot.py
```

启动后控制台会先显示 `Starting Xianyu bot...`，随后提示正在检查闲鱼登录态。首次会弹出浏览器二维码，用闲鱼 App 扫码（默认 300 秒）；登录态由 goofish-cli 存在 `~/.goofish-cli/cookies.json`，之后不用重复扫码。

> `start.bat` 必须是 Windows CRLF 换行；如果你用编辑器改过它并保存成 LF-only，双击可能没反应。批处理里已设置 `GOOFISH_NO_CHROME_BOOTSTRAP=1` 跳过浏览器 Cookie 自动探测，并设置 `NODE_OPTIONS=--max-old-space-size=128`，避免低内存机器上 execjs 拉起的 Node 子进程初始化失败（`0xC0000142`）。

查看日志：

```bash
type D:/code/tool_box/tools/xianyu-bot/logs/bot.log
```

goofish-cli 自身的连接日志在 `logs/goofish_watch.log`。确认回复话术和触发时机正确后，把 `dry_run` 改成 `false` 并重启，才会真正发送消息。

## 配置说明

| 字段 | 含义 |
|---|---|
| `cli_path` | goofish-cli 可执行文件路径，可指向 fork 的安装 |
| `auto_login` | 未登录时是否自动弹浏览器扫码 |
| `qr_timeout_sec` | 扫码等待时间 |
| `dry_run` | `true` 只记录不发送 |
| `cooldown_sec` | 同一会话两次回复的最小间隔，默认 45 秒 |
| `max_replies_per_conversation` | 单个会话本次运行最多自动回复次数，默认 3 |
| `watch_restart_sec` / `max_restarts` | 连接断开后的重连间隔和次数上限 |
| `send_timeout_sec` | 单次发送超时 |
| `log_level` | 日志级别 |

回复内容和关键词在 `replies.json`，沿用之前的 1 元/篇话术，顺序匹配，命中第一条即返回。

## 安全与风控

- 这是网页协议自动化，不是闲鱼官方 API；无个人卖家 API 可用，账号风控风险始终存在。
- 只登录你自己的账号；不要多开实例，不要高频群发。
- 不要把 `~/.goofish-cli/cookies.json` 发给任何人，也不要提交到 Git。
- 遇到风控/验证、退款、价格争议、术语争议，立刻人工接管。
- 机器人重启后冷却计数会清零；`dry_run` 期间也会计入次数，便于观察节奏。

## 故障排查

| 现象 | 处理 |
|---|---|
| 双击 `start.bat` 没反应/闪退 | 确认文件是 CRLF 换行；把 bat 拖进 CMD 窗口运行看报错；确认 Python 路径存在 |
| 启动后一直停在检查登录态 | 正常首次约几秒；若超过 30 秒无二维码，运行 `goofish auth login --qr` 手动登录 |
| `cookie 文件不存在` | 运行 `auth login --qr`，或确认浏览器已登录 goofish.com 后运行 `auth login` |
| 日志一直 `message watch` 断开 | 看 `logs/goofish_watch.log`，多为登录态过期或触发风控；重新扫码 |
| `WS 会话异常：(3221225794, '', '')` | 低内存机器上 execjs 启动 Node 失败。已在当前 venv 把 `goofish_cli/core/sign.py` 的 `generate_mid/uuid/device_id` 改为纯 Python 实现（备份 `data/cache/goofish_sign_original.py`）；重装 goofish-cli 后需重新打补丁 |
| `ProxyError ... Tunnel connection failed: 502 Bad Gateway`（访问 `h5api.m.goofish.com`） | 进程被注入了指向本机的 HTTP(S) 代理（如 `127.0.0.1:xxxx`），国内闲鱼 API 经它转发失败。`bot.py` 和 `webui.py` 已自动剔除指向 `127.0.0.1/localhost/::1` 的代理变量；若用了非本机代理导致 502，请检查该代理是否可用。修复后需重启机器人 |
| 买家发来消息但没回复 | 先确认 `dry_run` 是否仍为 `true`；再看关键词是否命中 `replies.json` |
| 发送失败 | 看日志里的 CLI 返回；可能是限流，稍后人工回复 |
| 想回到旧版 | 用 `bot_dom_legacy.py` 替代 `bot.py`，但旧版依赖页面选择器，易失效 |
