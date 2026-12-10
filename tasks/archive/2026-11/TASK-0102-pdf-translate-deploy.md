# TASK-0102 PDF 翻译服务 0 成本公网部署

- **状态**：已完成
- **优先级**：高
- **项目**：tools/pdf-translate-service
- **创建日期**：2026-11-23
- **完成日期**：2026-11-23

## 原始需求

用户要求把 PDF 论文翻译服务部署发布到 WorkBuddy 上，明确选择「0 成本，完整可用的部署方案」：下单后能上传 PDF、自动翻译、随时查看进度、下载译文。

## 需求分析

- **目标**：以 0 元成本实现线上真实可上传 PDF、翻译、看进度、下载的完整链路。
- **方案演进**：原定 HF Space（海外慢、需注册）→ 改用 ModelScope 魔搭创空间国内站（快、16GB 内存、Docker/FastAPI）。
- **涉及数据**：
  - `data/output/pdf-translate-modelscope-space/`：创空间 Docker 后端上传包（含 web/ 同源前端）
  - `data/output/pdf-translate-workbuddy-demo/`：WorkBuddy 静态引导页
  - `data/output/pdf-translate-modelscope-deploy-result.json`：部署结果

## 方案（已确认）

- **实现思路**：WorkBuddy 免费发布静态引导页 → ModelScope 国内站免费 Docker 创空间（2 核 CPU + 8GB 内存）运行 FastAPI + pdf2zh-next 真实引擎 + 禁译术语表 + SiliconFlowFree 免 key LLM。
- **关键决策（鉴权绕行）**：ModelScope 的 `ms.show` 公网域名裸访问返回 403、`api-inference` 专用域名强制要 MS Bearer token。**解决办法：把前端也集成进创空间 `web/` 目录，用根路由托管、`API_BASE` 设空串同源**。用户在创空间页面 iframe 内访问时平台会话自动注入，前后端同源，无需任何 token。个人 token 绝不写入前端。
- **风险与限制**：免费创空间首次唤醒 10–30 秒；任务/产物进程内不持久化；公开 demo key 不适合正式收费；未在本机做真实翻译质量验收（本机 6GB 内存不足，真实引擎在创空间 8GB 环境跑）。

## 子任务

- [x] 需求分析与方案确认
- [x] 原子领号并登记任务
- [x] 准备 ModelScope 免费后端包（server/engine/config/requirements/Dockerfile）
- [x] 前端集成进创空间（web/ + 根路由 + 同源 API）
- [x] 创建并部署 ModelScope 创空间（用户提供 token，owner=iayuhg）
- [x] 发布 WorkBuddy 引导页
- [x] 验证线上链路
- [x] 更新文档与归档

## 验收标准

> 三态：`[x]` 真机验收通过 / `[~]` 开发完成或自测通过、待真机 / `[ ]` 未完成。

- [x] WorkBuddy 引导页可打开（`[x]` 真机：deploy verified=true）
- [x] ModelScope 创空间构建成功、状态 Running（`[x]` 真机：API 查询确认）
- [x] 后端 `/api/health` 返回 `engine_mode=real`（`[x]` 真机：api-inference + token 返回 200）
- [x] 线上上传真实 PDF → task_id 返回、配额扣减（`[x]` 真机：task 57885feced354650）
- [x] 进度查询接口正常返回 running 状态（`[x]` 真机）
- [x] 前端在创空间 iframe 内完整渲染四步界面（`[x]` 真机：浏览器 snapshot 确认）
- [x] 前后端同源集成，前端不泄露个人 token（`[x]` 真机：根路由返回前端、API_BASE 空串）
- [x] 线上真实翻译到下载 mono/dual 全流程（`[x]` 真机：修复引擎后 2 页真实论文 done，mono/dual 出片并下载验证，中文译文正常、技术术语保持原样；glossary 因 Bing 不支持自动术语提取未产出）
- [x] README 与项目地图同步更新（`[x]`）

## 交付地址

- WorkBuddy 引导页：https://pdf-translate-service.app.workbuddy.host/?sharecode=MWGPIG5OQ5
- ModelScope 创空间（实际服务）：https://modelscope.cn/studios/iayuhg/pdf-translate-service
- API 专用地址（运维用）：https://studio-iayuhg-pdf-translate-service.api-inference.modelscope.net

## 变更记录

> 只记关键决策与偏差。
- 2026-11-23 创建；确认 WorkBuddy 网站 + 0 成本后端方案。
- 2026-11-23 HF Space 改为 ModelScope 创空间（国内速度 + 内存 + 免注册门槛差异）。
- 2026-11-23 发现创空间 API 平台层鉴权，改用「前后端同源集成进创空间」绕行，个人 token 不落前端。
- 2026-11-23 线上实测报 `ConnectTimeout`（SiliconFlowFree 免费端点 api*.pdf2zh-next.com 国内不可达，实测 24s）。修复：engine.py 引擎可配置，默认切 Bing（免 key、国内 1.3s 可达）；Bing 不支持 glossary/prompt 已跳过。重建后 2 页真实论文翻译 done，mono/dual 出片验证通过。要 LLM 流畅译文可设 TRANSLATE_ENGINE=siliconflow + SILICONFLOW_API_KEY。
