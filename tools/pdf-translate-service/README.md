# pdf-translate-service — PDF 论文翻译售卖服务

把「PDF 英译中」做成可在闲鱼/小红书/微店售卖的自动化服务：买家下单 → 上传 PDF → 自动翻译 → 看进度 → 下载译文。

## 核心价值：混合引擎（集成两工具优点）

上一轮对比（TASK-0098）发现两个工具各有千秋：

| 工具 | 优点 | 缺点 |
|---|---|---|
| pdf2zh 1.9.11 + Bing | 公式/图表标注零失真 | 译文生硬，人名误译 |
| pdf2zh-next 2.10.2 + LLM | 译文流畅地道、出术语表 | 过度翻译图表标注和公式符号 |

**本服务采用后者 + 禁译约束**，一个引擎同时拿到两者优点：

- 用 `config/no_translate_glossary.csv`（hyperscan 强制匹配）把公式符号、图表英文标注、技术缩写锁成原文
- 用 `config/system_prompt.txt` 强化 LLM 只翻正文
- 规避双引擎并行导致的内存溢出（本机 6GB 内存实测双引擎必崩）

## 架构（混合部署）

```
闲鱼/小红书/微店（自动发货发上传链接）
        ↓ 买家
交付网站 web/index.html（公网沙箱，免费）
  ├─ 订单号+手机号短信核验（WorkBuddy 云服务 Auth）
  ├─ 上传文件 / 进度展示 / 下载（云服务 Storage + Database）
        ↓ API 调用
翻译服务 server.py（云服务器，约 50-100 元/月）
  └─ engine.py → pdf2zh-next 混合引擎（单线程串行，防 OOM）
```

**为什么翻译引擎不放公网沙箱**：沙箱是临时单端口环境，依赖部署时装、模型不持久化、内存受限。实测本机跑两个引擎就 OOM，沙箱更不可能。所以网站放免费沙箱、引擎放独立服务器。

## 三种运行模式（web/config.js 的 MODE）

| 模式 | 用途 | 依赖 |
|---|---|---|
| `mock` | 纯前端演示，看完整流程 | 无 |
| `local` | 连本地/云服务器翻译服务 | server.py |
| `cloud` | 短信验证码走 WorkBuddy 云服务真实 OTP | 云服务 + publicConfig |

## 快速开始

### 1. 演示（立即可看）
```bash
cd web && python -m http.server 8899
# 打开 http://localhost:8899 ，订单号任意≥6位，手机号11位，验证码 123456
```
MODE 默认 `mock`。

### 2. 本地翻译服务
```bash
# 用已装好的 next venv（含 fastapi + pdf2zh-next）
source D:/code/tool_box/data/cache/pdf2zh-next-venv/Scripts/activate
cd tools/pdf-translate-service
export API_KEY="your-strong-key" ALLOWED_ORIGINS="https://your-site.workbuddy.link"
export HF_ENDPOINT="https://hf-mirror.com"
uvicorn server:app --host 0.0.0.0 --port 8000
```
把 `web/config.js` 的 MODE 改为 `local`，API_BASE 指向服务地址。

### 2b. 本地端到端测试（mock 引擎，本机内存不足时用）

真实引擎（pdf2zh-next / onnx 模型）需 1.5GB+ 可用内存，本机 6GB 但常驻占用后所剩无几，
加载会报 `Arena alloc failed`。用 mock 引擎可在无重型引擎的情况下跑通完整交付链路：
上传 → 任务队列 → 逐页进度 → 下载，产物是带 `[LOCAL TEST - MOCK]` 标注的真实 PDF（页数正确、可打开）。

```bash
# 终端1：mock 模式服务
source D:/code/tool_box/data/cache/pdf2zh-next-venv/Scripts/activate
cd tools/pdf-translate-service
ENGINE_MODE=mock uvicorn server:app --host 127.0.0.1 --port 8000
# 终端2：网站（config.js 设 MODE='local', API_BASE='http://127.0.0.1:8000'）
cd web && python -m http.server 8899
```
`/api/health` 会返回 `engine_mode` 字段确认当前模式。上服务器后去掉 `ENGINE_MODE=mock` 即切回真实引擎，前端无需改动。

**两个踩坑（2026-11-23 实测）**：
1. `config.js` 的 API_BASE 必须写 `127.0.0.1` 而非 `localhost`——Windows 下浏览器可能把 localhost 解析到 IPv6 `::1`，而 uvicorn 绑定 IPv4，导致 "Failed to fetch"。
2. `server.py` 的 CORS `allow_headers` 必须包含 `X-Order-Id`、`X-Phone-Hash`——前端验证流程会带这三个自定义头，缺任意一个则 OPTIONS 预检返回 400 `Disallowed CORS headers`，POST 发不出去。

### 3. 生产上线（混合部署）
1. 租一台云服务器（≥4GB 内存，推荐 2核4G，约 50-100 元/月）
2. 服务器上建 Python 3.11 venv，装 `pdf2zh-next==2.10.2 + fastapi + uvicorn python-multipart`
3. 预热模型：`pdf2zh_next --warmup`（下载 DocLayout-YOLO 到 ~/.cache）
4. 用/systemd 或 supervisor 常驻 `uvicorn server:app`
5. 网站用 WorkBuddy 云服务发布（短信 OTP + Storage + Database），publicConfig 填入 config.js，MODE 改 `cloud`
6. 在闲鱼/小红书/微店开店，用「自动发货」把网站链接发给买家

### 4. 0 成本公网部署（2026-11-23 已上线）

不租服务器也能跑真实引擎，采用「WorkBuddy 引导页 + ModelScope 魔搭创空间」：

- **引导页**：`data/output/pdf-translate-workbuddy-demo/`（静态，发布到 WorkBuddy）
  https://pdf-translate-service.app.workbuddy.host/?sharecode=MWGPIG5OQ5
- **实际服务**：ModelScope 国内站 Docker 创空间（2核8G，真实引擎）
  https://modelscope.cn/studios/iayuhg/pdf-translate-service
- **部署包**：`data/output/pdf-translate-modelscope-space/`（server + engine + config + web/）

关键坑与解法：

1. **创空间 API 平台层鉴权**：`ms.show` 公网域名裸访问返回 403；`api-inference` 专用域名强制要 ModelScope Bearer token。前端若直连需把个人 token 写死 = 泄露账号。
   **解法**：把前端也放进创空间 `web/` 目录，server 加根路由托管、`config.js` 的 `API_BASE` 设空串同源。用户在创空间页面 iframe 内访问时平台会话自动注入，前后端同源，无需任何 token。
2. **非 force push**：创空间初始化已有 master 提交，受保护分支禁止 `--force`；需先 fetch 再普通 push。
3. **硬件规格**：`platform/2v-cpu-8g-mem`，端口必须 `7860`，持久化目录 `/mnt/workspace`。
4. 真实引擎首次启动要加载 ONNX，进度会停 0% 一段时间，属正常。

**翻译引擎选择（`TRANSLATE_ENGINE` 环境变量，默认 `bing`）**：

| 引擎 | 端点 | 国内可达 | glossary/prompt | 译文 | key |
|---|---|---|---|---|---|
| `bing`（默认） | bing.com | ✅ 1.3s | ❌ 不支持 | 稍生硬但保真强、术语不乱翻 | 免 |
| `siliconflow` | api.siliconflow.cn | ✅ 1s | ✅ 支持 | 流畅 + 禁译术语表 | 需 `SILICONFLOW_API_KEY` |
| `modelscope` | api-inference.modelscope.cn | ✅ 国内官方端点 | ✅ 支持 | 流畅 + 禁译术语表 | 需 `MODELSCOPE_ACCESS_TOKEN` |
| `siliconflowfree` | api*.pdf2zh-next.com | ❌ 超时24s | ✅ | 流畅 | 免 |

官方直连配置（在 ModelScope 创空间「设置 → Secret 管理」填写，不要提交到 Git）：

```text
TRANSLATE_ENGINE=siliconflow
SILICONFLOW_API_KEY=<你的 SiliconFlow API Key>
SILICONFLOW_MODEL=THUDM/GLM-4-9B-0414
SILICONFLOW_BASE_URL=https://api.siliconflow.cn/v1
```

或用 ModelScope 官方免费 API-Inference（需绑定阿里云并实名认证，每日约 2000 次调用）：

```text
TRANSLATE_ENGINE=modelscope
MODELSCOPE_ACCESS_TOKEN=<你的 ModelScope Access Token>
MODELSCOPE_MODEL=Qwen/Qwen3.5-27B
```

终端用户不需要填任何 Key；Token 只放服务端 Secret。`MODELSCOPE_MODEL` 默认 `Qwen/Qwen3.5-27B`。2026-11-24 实测 API-Inference 当前模型列表里没有 `Qwen2.5-7B`，可用 Qwen 模型包括 `Qwen3.5-27B`、`Qwen3.5-35B-A3B`、`Qwen3.8-27B` 等；具体以 `GET /v1/models` 返回为准。

**关键教训**：`SiliconFlowFree` 的免费代理端点 `api*.pdf2zh-next.com` 在国内创空间网络下 `ConnectTimeout`，导致「翻译子进程初始化失败」。默认改用 `bing` 后全链路跑通（2 页真实论文 mono/dual 出片验证通过）。Bing 是传统机翻引擎，不支持 glossary 和 system prompt，此时保真靠引擎自身公式/版式识别 + PDF 版面重建，`VulSPG`/`R-GCN` 等术语实测保持原样。若要 LLM 流畅译文 + 禁译术语表，在创空间 Secret 里设 `TRANSLATE_ENGINE=siliconflow`、`SILICONFLOW_API_KEY`；可选 `SILICONFLOW_MODEL` 和 `SILICONFLOW_BASE_URL`（默认 `https://api.siliconflow.cn/v1`）。也可设 `TRANSLATE_ENGINE=modelscope`、`MODELSCOPE_ACCESS_TOKEN`，走 ModelScope 官方 `api-inference.modelscope.cn/v1`，不走 `pdf2zh-next` 免费中转；代价是需实名认证且每日约 2000 次调用额度，论文按段落翻译消耗很快。**不要把 Key/Token 写进代码或提交到仓库。**

**工具 B 用的 LLM**：SiliconFlowFree 是硅基流动提供的免费通道，底层模型为 **GLM-4-9B**（由硅基流动 + pdf2zh_next + BabelDOC 联合提供，免 key、QPS 约 10–20）。这就是对比报告里「工具 B 译文流畅」的来源。客户端请求体只有 `{"text": ...}`，模型由服务端决定、不可配置。若要用自己的 Key 复刻这一效果，设 `TRANSLATE_ENGINE=siliconflow`、`SILICONFLOW_MODEL=THUDM/GLM-4-9B-0414`；官方模型广场里的完整模型名可直接填。`GET /api/health` 会返回当前 `translate_engine`、`siliconflow_model` / `modelscope_model`，不会返回任何 Key 或 Token。

**保真后处理开关（默认均开启）**：

| 环境变量 | 默认 | 作用 |
|---|---|---|
| `PRESERVE_FIGURE_TEXT` | `1` | 图内文字不翻译。翻译前关表格 OCR（`translate_table_text=False`）；翻译后用 DocLayout-YOLO 检测原文图/表区域，把原文渲染图覆盖到译文对应位置，图内标注 100% 保持原样。实测框架图 `Graph Node Embedding Phase`、代码图注释均恢复英文 |
| `FIGURE_DETECT_CONFIDENCE` | `0.7` | 图区域检测置信度阈值（0–1）。调低可检出更多图，但可能误伤正文块 |
| `NORMALIZE_VARIANT_CHARS` | `1` | 异体字归一化：出片后把 CJK 兼容表意字（U+F900–FAFF）用 NFKC 映射到标准字。`漏洞`→`漏洞`、`了`→`了`、`不`→`不` 等。改的是 PDF 字体 ToUnicode CMap，**版式/像素 100% 不变**，只让搜索和复制得到标准字 |

实现见 `postprocess.py` 两个函数：
- `normalize_pdf()`：CMap 映射法（非 redaction 重写——后者会破坏字体子集和版式）。实测 722 个兼容字→0，页面渲染像素完全一致。
- `restore_figure_regions()`：加载 DocLayout-YOLO（BabelDOC 自带，无需额外下载），检测 `figure`/`table` 类区域，原文高清渲染（3x）后覆盖译文。dual PDF 右半页自动加半页宽偏移。

注意：图区域被替换为原文位图（放大后仍清晰），该区域不再是矢量文字；图注（figure_caption）保持译文，这是期望行为。设为 `0`/`false` 可关闭开关，关闭后恢复引擎默认行为。

**为何不用引擎自带的 `figure_table_protection_threshold`**：该参数只控制"移除非公式线条"时对图表线条的保护，不拦截图内矢量文字的翻译，实测无效，故改用后处理覆盖方案。

限制：免费创空间会休眠（首次唤醒 10–30 秒）、任务/产物不持久化、demo key 不适合正式收费。正式售卖仍建议迁到国内付费服务器 + 短信 OTP + 落库。

## API

- `GET  /api/health` — 健康检查
- `POST /api/translate` — 上传 PDF（头：X-API-Key / X-Order-Id / X-Phone-Hash）→ 返回 task_id
- `GET  /api/translate/{id}` — 进度 `{status, progress, total, queued_ahead, outputs}`
- `GET  /api/download/{id}/{mono|dual|glossary}` — 下载产物

## 防白嫖设计

- 订单号本身会被转发分享 → 绑定手机号短信核验
- 前端传手机号哈希（生产应由服务端加盐哈希）
- 单订单限 5 次（server.py `ORDER_LIMIT`，生产应落库持久化）
- API Key 仅服务端与网站共享；**生产前端不应出现长期密钥**，应由服务端签发短时令牌

## 风险与限制

- **成本**：云服务器 50-100 元/月是硬需求；SiliconFlowFree 免费但慢（11 页约 6 分钟）且国内常超时；ModelScope API-Inference 有每日免费额度（约 2000 次），PDF 分段请求消耗快，量大仍需付费引擎
- **内存**：引擎单任务需约 1.5GB 可用内存，服务已设 max_workers=1 串行，并发靠排队
- **隐私**：正文会发给第三方翻译服务；未发表/涉密论文不可用，网站已有显著提示
- **合规**：平台虚拟服务有审核风险，走「自动发货发链接」而非平台内交易文件中转
- **禁译表**：当前是通用技术元素清单；特定领域应扩充 `no_translate_glossary.csv`
- **真机验收**：混合引擎禁译效果因本机内存不足（仅剩 400MB）未能实测，待服务器环境验证；网站 mock 流程已在浏览器验证通过

## 相关

- 对比报告：`data/output/translate_compare/对比报告.html`
- 任务：`tasks/active/TASK-0120-pdf-translate-service.md`
