# TASK-0132 修复 cloud.js llmText() 误把 models.list() 裸数组解构成 {data}

- **状态**：进行中
- **优先级**：高
- **项目**：tools/french-learner
- **创建日期**：2026-12-11
- **完成日期**：

## 原始需求

> "继续排查，去查为什么普通用户看不到 AI 模型" → 根因定位后用户确认："确认修复+验证（推荐）：改 1 行解包 + 加契约单测 + 升 SW + 重发 + 真机复验拿 5 键 verdict FULL。"

## 需求分析

- **目标**：修复 `llmText()` 取模型解包错误，恢复 chat/翻译/VN 语义判定三条 LLM 链路，让真机拿到 5 键 verdict FULL，闭环 TASK-0125 最后一个 `[~]`。
- **根因（取证确凿）**：
  - `cloud.js:270` 写 `const { data: models, error: listError } = await sdk.llm.models.list()`，把返回值当 `{data,error}` 解构。
  - SDK 官方文档（`skill-cloud-service/references/llm/management.md`）与真机取证（`tests/e2e/llm_models_probe.sh`）双重确认：`models.list()` 返回**裸数组**（实测 `isArray:true, len:15`），`.data` 为 undefined → `models=undefined` → `(models||[]).find()` 返回 undefined → 抛"暂时没有可用的模型"。
  - Git blame：该行自 2026-12-09（`2b02226`）就是这样，非近期回归；一直错，只是 VN verdict 路径（TASK-0130）才第一次触发 llmText 暴露。
  - 排除项：relay HTTP 200 正常转发（`/.cloud/llm/models` 响应体完整）、平台模型 15 个全 enabled、token 正常——均非根因。
- **改动点**（引用项目地图 `docs/project_content.md`）：
  - `deploy_workbuddy/frontend/js/cloud.js`（llmText 解包 1 行）
  - `deploy_workbuddy/frontend/sw.js`（缓存版本升位）
  - `deploy_workbuddy/frontend/index.html` 版本引用（若有 `?v=`）
  - 外层镜像 `deploy_workbuddy/js/`（按既定双副本约定同步）
  - 新增契约单测（锁住"裸数组取模型"契约）
- **涉及数据**（引用数据地图 `docs/data_content.md`）：无数据文件改动；仅前端 JS。

## 方案（已确认）

> 用户 2026-12-11 确认"改 1 行解包 + 加契约单测 + 升 SW + 重发 + 真机复验拿 5 键 verdict FULL"。

- **实现思路**：`models.list()` 返回裸数组，直接 `const models = await sdk.llm.models.list()`；SDK 失败会 throw（无 error 字段可解构），删掉 listError 分支。保持后续 `find(m => m.disabled !== true)` 与 chat 调用不变。
- **改动点清单**：
  - cloud.js:270-271 解包修正
  - 契约单测：用 mock SDK 返回裸数组 + 返回空数组两种情形，断言取到 model.id / 抛"暂时没有可用的模型"
  - sw.js 缓存版本 v15→v16 + 版本号同步 + 双副本镜像
  - 重新发布（完整后端参数）+ 真机复验 verdict FULL
- **风险与限制**：
  - 这是全局 LLM 入口，改动影响 chat/翻译/VN 判定三条链路——修好是正向，但必须全量前端回归零回退。
  - 真机复验需要用户提供验证码（抗重启脚本 send→verify 流程）。
- **用户确认日期**：2026-12-11

## 子任务

- [ ] 领号登记 + 独立提交
- [ ] 修 cloud.js 解包 1 行 + 契约单测
- [ ] 全量前端回归零回退 + SW 升位 + 双副本同步
- [ ] Git 提交（子仓库 + 根仓库）
- [ ] 重新发布（完整后端参数）+ 线上核验
- [ ] 真机复验拿 5 键 verdict FULL（用户验证码）
- [ ] 收尾：任务卡归档、地图、记忆、提醒 Git

## 验收标准

- [ ] `[~]` 契约单测通过：裸数组取到 model.id、空数组抛"暂时没有可用的模型"
- [ ] `[~]` 全量前端回归 199+/199 零回退
- [ ] `[~]` 发布成功、链接不变、health=1.0.0、线上 cloud.js 解包特征串与本地一致
- [ ] `[ ]` 真机 verdict 5 键 FULL 落库（vn_enforce_full_e2e.sh 输出 `verdict=FULL`，需用户验证码）
- [ ] `[ ]` 真机 chat/翻译链路不再报"暂时没有可用的模型"（可选抽查）

## 变更记录

- 2026-12-11 创建并领号；根因来自 TASK-0130/0132 两轮真机取证，SDK 文档 + llm_models_probe.sh 双重确认为裸数组解包 bug。
