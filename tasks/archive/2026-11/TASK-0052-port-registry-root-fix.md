# TASK-0052 根治端口漂移与自动打开错服务（workbuddy-multi-account）

- **项目**：workbuddy-multi-account
- **创建日期**：2026-11-20
- **完成日期**：2026-11-20
- **优先级**：高
- **状态**：已完成

## 需求背景

用户："根治问题，我不想再看到这个问题出现。"

此前的端口方案是：start.bat 用 `netstat` 探测 8000，被占就从 8001–8019 找空位，把端口写进 `WORKBUDDY_MA_PORT` 传给 server 和 `open_browser.ps1`。实际反复出现"自动打开的是另一个服务"：

- 8000：旧版 JSON 僵尸服务（CIM 查不到、taskkill 杀不动）
- 8001：french-learner（`uvicorn app:app --port 8001`）
- 本工具：漂到 8002/8010，但浏览器常打开 8000/8001 的旧页面
- `cleanup_old_service.ps1` 只匹配命令行同时含 `uvicorn` 和 `server:app` 的进程，而本工具实际以 `python server.py` 启动 → 旧实例永远杀不掉，端口层层堆积

## 根因

1. 端口由 bat "探测"，服务启动时才真正 bind，二者之间有 TOCTOU 竞态；
2. 端口通过环境变量在进程间传递，浏览器 helper 只能"猜"；
3. 判断健康只检查 HTTP 200，不检查服务身份，其他工具的 `/health` 同样返回 200；
4. 清理脚本的进程识别规则与实际启动命令不匹配。

## 方案与改动

- `config.py`：默认端口改 8010，专属段 8010–8029；新增 `SERVICE_NAME`、`PORT_FILE`。
- `services/port_registry.py`（新增）：`candidate_ports()`（手动端口为严格模式）、`bind_first_available()`（bind+listen 成功后返回保持监听的 socket，刻意不设 `SO_REUSEADDR`）、`write_port_file()`（原子写 + fsync）、`read_port_file()`（schema/service/url 校验）、`clear_port_file(expected_pid)`（防多实例互删）。
- `server.py`：main() 先 bind 再 `uvicorn.Server.run(sockets=[sock])`，成功后写注册表、退出时清理；`/health` 增加 `service`/`port` 身份字段；删除重复路由。**必须传 app 对象而非 `"server:app"` 字符串**，否则 uvicorn 二次导入模块导致身份字段为空。
- `open_browser.ps1`：只读注册表，不接收端口；`/health` 校验 service 身份通过才 `Start-Process`；校验失败或 stale 注册表一律不开浏览器（exit 1）。
- `cleanup_old_service.ps1`：按注册表 pid + 专属段 LISTENING 进程定位；命令行含 `server.py`/`server:app` 且不含 `app:app` 才停；停后删除失效注册表。
- `start.bat`：不再探测端口/设置 `WORKBUDDY_MA_PORT`；用绝对路径 `python "%~dp0server.py"` 启动便于识别；浏览器 helper 后台读注册表。
- `tests/test_port_registry.py`（新增 10 例）、README v1.6.0、项目地图、lessons、工作日志。

## 验收结果

- [x] `py_compile` 通过；`unittest discover` **28/28 通过**（含新增 10 例）
- [x] 临时实例 `:8015` 写出注册表，`/health` = `{"status":"healthy","service":"workbuddy-multi-account","port":8015}`
- [x] 同端口第二实例（严格模式）立即 `exit=1`，注册表 pid 保持不变
- [x] 强杀服务后 `open_browser.ps1 -DryRun` 拒绝打开（`exit=1`）
- [x] `cleanup_old_service.ps1 -DryRun` 只识别本工具 PID；实跑停掉该实例并清除注册表，端口释放
- [x] 清理范围扩到历史端口段 8000–8029：清掉 8002 上旧版实例（PID 6404），8001 法语服务与 8000 查不到命令行的僵尸均未受影响
- [x] 回归修复：发现法语 ASR 子服务也用 `asr_service\server.py`，会被通用 `server.py` 规则误杀；排除规则补上 `asr_service`/`french-learner`/ExecutablePath 校验，DryRun 实测 8011 ASR 存活且 4 个进程全部正确跳过
- [x] `start.bat` 端到端：服务 bind 8010，浏览器自动打开 `/` 与 `/api/accounts/list` 均 200，注册表与身份校验正确
- [x] 测试服务全部停止，8010 已释放；8000 历史僵尸未处理（需重启机器）

## 遗留与风险

- 8000 上的旧僵尸进程只能重启机器清除；本工具已换专属段，不再受影响。
- 浏览器 helper 超时（60s）会明确报错而非开错页面，符合"宁可不开"的设计。
- 本轮未提交 git；仓库存在多个并行任务的未提交改动，提交时须按文件精确 add。
