# TASK-0056 ASR 端口冲突根治（8010 → 8011）

- 日期：2026-11-20
- 状态：已完成归档
- 类型：环境/端口冲突（两次规则：端口类问题第 N 次，本次按根因处理——默认端口让出）

## 现象（用户报告"语音转写404"）
日志混排导致误判：`POST /transcribe 200 OK`（转写实际成功）+ `GET /api/accounts/list 404`（不是我们的请求）。

## 根因
`:8010` 被 **WorkBuddy multi-account 服务**（PID 25040）占用：
- 它的客户端轮询 `/api/accounts/list`（服务未实现该端点 → 404），uvicorn 访问日志与 ASR 日志混在同一窗口
- ASR 服务默认 8010 无法启动/被挤走

## 修复（最小完整）
| 文件 | 改动 |
|---|---|
| `asr_service/server.py` | 默认端口 8011，可 `YAYA_ASR_PORT` 覆盖 |
| `backend/app.py` | `YAYA_ASR_URL` 默认 → 8011 |
| `start.bat` | check_port/排除列表 9 处（GBK 编码，二进制安全替换） |
| `asr_service/start_asr.bat` | 提示文案 |
| `README.md` / `docs/ARCHITECTURE_V2.md` | 端口引用同步（QA_* 等历史文档保留原样） |

## 验收
- ASR :8011 `/health` OK（small/beam5/门控参数齐）
- 主后端 :8001 恢复，`/api/asr/status` available:true（指到 8011）
- TTS 代理 200（10KB mp3 真实合成）
- transcribe 端到端：正弦波测试音频被低置信门控正确拒绝（40001"没听清"），链路+门控正常

## 教训
- **GBK 编码文件（.bat）不能用 Edit 工具**（UTF-8 读写会损坏中文，76 行全坏）；用 Python `open('rb')` + `bytes.replace` 二进制安全替换。git checkout 恢复 + 重做仅 1 分钟，教训：改非 UTF-8 文件前先 `file`/解码验证
- 同窗口多进程日志混排易误判：先确认 404 的路径属于哪个服务（grep 项目代码零命中 → 查 `/health` 的 service 字段识破真身）
