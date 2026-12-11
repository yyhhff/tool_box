# TASK-0133 语义判定指定快速模型，根治 verdict=NULL 超时降级

- **状态**：已完成（开发完成 / 自测通过 / 真机验收通过）
- **优先级**：高
- **项目**：tools/french-learner
- **创建日期**：2026-12-11
- **完成日期**：2026-12-11

## 原始需求

> 122461（提供 OTP 继续 TASK-0132 verdict 真机复验）

复验结果：闭环 PASS（verify=OK / turn id=15 / step code=0 / semantic_mode=enforce / trace step_no=1），但 `semantic_verdict=NULL`。继续排查后确认新根因：默认模型 `auto` 跑完整语义提示耗时 25.7 秒，前端判定超时仅 3.5 秒；实测 `deepseek-v4.1-flash` 1.0 秒返回合法 5 键判定。用户 2026-12-11 确认方案「指定快速模型（推荐）」。

## 需求分析

- **目标**：让 VN P7 语义判定在既有 3.5 秒预算内拿到 5 键 verdict 并随 RPC 落库；不改变聊天/翻译链路的模型选择。
- **改动点**（引用项目地图 `docs/project_content.md`）：
  - `tools/french-learner/deploy_workbuddy/frontend/js/cloud.js`（`llmText` 增加可选模型偏好）
  - `tools/french-learner/deploy_workbuddy/frontend/js/vn_semantic.js`（判定专用模型偏好）
  - `tools/french-learner/deploy_workbuddy/frontend/js/api.js`（判定调用传模型偏好 + cache-bust 版本）
  - `tools/french-learner/deploy_workbuddy/frontend/sw.js`（缓存版本）
  - 外层 `deploy_workbuddy/js/` 历史镜像同步
- **涉及数据**（引用数据地图 `docs/data_content.md`）：
  - `deploy_workbuddy/frontend/js/vn_semantic.js`：判定契约与超时配置
  - `tools/french-learner/tests/e2e/vn_enforce_full_e2e.sh`：真机 verdict FULL 复验

## 方案（已确认）

- **实现思路**：`llmText` 接受可选 `model`（字符串或优先列表），在可用模型列表内按偏好选取、缺失时回退到原首模型；`vn_semantic.requestSemanticVerdict` 传 `['deepseek-v4.1-flash','hy4flash-free','fast-model']`，保持 3.5 秒超时不变。聊天/翻译继续走原默认选择。
- **改动点清单**：
  - `cloud.js`：`llmText({...,model})` 偏好选模（不改 SDK 调用结构）
  - `vn_semantic.js`：导出 `SEMANTIC_MODEL_PREFERENCE` 并传入 llmText
  - `api.js` / `main.js` / `cloud-login.js`：cloud.js import `?v=13`；`api.js` 的 vn_semantic import 加 `?v=13`
  - `sw.js`：`yaya-cache-v16` → `v17`
  - 双副本同步 + 单测补例 + 发布 + 真机 FULL 复验
- **风险与限制**：
  - 模型可用列表由平台动态返回，偏好全部缺失时回退原首模型，verdict 可能再次因慢模型超时降级（不阻断 step）。
  - 分享网关/免密钥 LLM 依赖平台；真机需要新 OTP（上一码一次性已用）。
- **用户确认日期**：2026-12-11

## 子任务

- [x] 1. 代码改动 + 缓存版本 + 双副本同步（5 个 JS md5 一致，E2E 默认版本升 v13）
- [x] 2. 单测补齐并回归（200 例 / 198 pass / 2 fail；2 fail 为既有「总开关默认关闭」断言遗留，非本次引入）
- [x] 3. 发布上线并线上核验新代码与版本（同链接重发布 verified=true；线上命中 v13/v17 特征串）
- [x] 4. 真机 OTP 复验 verdict=FULL，归档与地图/Git 提醒（见下）

## 验收标准

- [x] 验收 1：`llmText` 通过偏好列表选中 `deepseek-v4.1-flash`，无偏好时行为不变（单测已加，绿）
- [x] 验收 2：`vn_semantic` 判定调用携带模型偏好，解析仍严格 5 键（单测已加，绿）
- [x] 验收 3：线上 `cloud.js?v=13` / `vn_semantic.js?v=13` 命中新代码，SW 缓存 v17（HTTP 200 + 特征串全命中）
- [x] 验收 4：真机 `vn_enforce_full_e2e.sh 148613` 输出 `verdict=FULL`；verify=OK / turn id=16 / step code=0 / semantic_mode=enforce / trace step_no=1 / 5 键 verdict 落库（intent=other、confidence=0.8、evidence_fr="On y va"、redline_flag=false、subject_feel=neutral）

## 变更记录

- 2026-12-11 创建：根因实测（auto 25.7s / 3.5s 超时 vs deepseek-v4.1-flash 1.0s），用户确认指定快速模型方案。
- 2026-12-11 真机签收：OTP 重发一次后 `148613` 验证成功，verdict=FULL 闭环打满；TASK-0125 核心目标（5 键真值落库）达成。
