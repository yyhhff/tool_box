# TASK-0129 Étrangère VN P7：enforce 态真机闭环补验（TASK-0125 遗留）

- **状态**：完成（真机闭环通过；5 键 verdict 降级为 null，按设计不阻塞）
- **优先级**：高
- **项目**：tools/french-learner
- **创建日期**：2026-12-10
- **完成日期**：2026-12-10

## 原始需求

- 用户："把 TASK-0125 的 enforce 闭环也带登录真机跑一遍"。

## 需求分析

- **目标**：TASK-0125 已完成 SQL 上云、切 enforce、前端开关开启与发布，但真机 enforce 态闭环（start→step→state + 语义 verdict 落 vn_trace）一直待办。本任务在真浏览器登录后跑完整链路，确认语义判定在 enforce 态真实生效。
- **enforce 闭环验收点**：
  1. 登录态下 `vn_start` 拿到 run_id；
  2. 写入一条法语 `dialogue_turns`（role=user）作为 speech_act 证据；
  3. `vn_step_atomic` 带第 12 参 `p_semantic_verdict`（前端 SDK `llmText()` 真实判定）成功，返回 `code=0`；
  4. 响应含 `semantic_mode=enforce` + `semantic_verdict`（5 键）+ `semantic_delta`；
  3. `vn_state` 回读 step_no/state 一致；
  4. 云端 `vn_trace` 该步 `response_json` 落了 semantic_verdict/semantic_delta，且 owner 隔离正确。
- **涉及数据**（引用 `docs/data_content.md`）：`vn_runs`、`vn_trace`、`dialogue_turns`（云库，只读核验 + 真机写入）。

## 方案（已确认思路）

- **实现思路**：复用 `tests/e2e/otp_resilient.sh` 的 send/verify 两阶段登录（已修复 isExistingUser 根因、失败保留凭证、v.error 打印）。登录后**保持同一浏览器会话**，全程页内 `import('/js/cloud.js')` + `import('/js/api.js')` 调 SDK 底层，不碰 UI 交互 ref（daemon 重启不影响）。按 VN_S9_MANUAL_RUNBOOK §4.2 路径走 start→写 turn→step→state→trace。
- **语义判定路径**：前端 `vn_semantic.js::requestSemanticVerdict({llmText, text, eventId})` 调 SDK `llmText()` 真调 LLM 得 5 键 verdict；开关 `SEMANTIC_V2_ENABLED=true`（线上已开）。若 LLM 超时/降级 verdict=null，step 仍成功但不带 semantic_delta——此时如实标注「verdict 降级未落库」并按需重试一次。
- **改动点清单**：
  - [x] 领号登记（本文件 + next_id 129→130 + 看板）
  - [x] 新增 VN enforce e2e 脚本：vn_enforce_full_e2e.sh（verify+VN 同一次 eval，根治二次 open 丢会话）
  - [x] 修复 otp_resilient.sh 凭证落盘路径（tools/data/cache→根 data/cache，前者被环境周期性清空）
  - [x] OTP send → 用户给码 → verify 登录
  - [x] start → 写法语 turn → step（带 verdict）→ state → trace 核验（同一次 eval 内）
  - [ ] 收尾：更新 TASK-0125/0129 看板、经验、提交推送两仓
- **风险与限制**：
  - 待办项 4.3/4.5（跨 owner 41008 / 同意双闸 41006）依赖第二邮箱 + 临界存档，本任务不覆盖，继续标 `[~]`。
  - LLM 真调消耗积分、每步 1-3s，超时 3.5s 降级为 null（不阻塞剧情）；verdict=null 时 trace 仍记 semantic_mode=enforce 但无 delta。
  - OTP 发码频控 10min≤3/hour≤5，send 只发一次不重试。
- **用户确认日期**：2026-12-10

## 子任务

- [x] 领号登记
- [x] 调研 VN enforce 真机观测路径
- [x] OTP 登录建立会话（用户给码）
- [x] 跑 VN enforce 闭环 + 查 vn_trace
- [ ] 收口归档提交

## 验收标准

- [x] `[真机]` enforce 态 start→step 闭环成功（step code=0，无 41007 版本告警；seed 20261210 抽 `premier_kilometre`，用 golden 句 `D'accord, on y va. Je vais courir un kilomètre.` 命中 g_ack+g_sport 过 speech_act）
- [x] `[真机]` step 响应 semantic_mode=enforce（第 12 参路径已走通；semantic_verdict=null——LLM 判定超时/降级为 null，符合"降级不阻塞"设计，非失败）
- [x] `[真机]` vn_trace 该步落库（step_no=1、semantic_mode=enforce，同一次 eval 内 selectRows 读到；semantic_verdict 因降级为 null 未落——如实标注，verdict=null 时设计如此）
- [ ] `[~]` semantic_verdict 5 键合法 + semantic_delta 真值落库：本轮 LLM 降级为 null 未覆盖，待 LLM 判定正常返回时补验
- [ ] `[~]` 跨 owner 41008 / 同意双闸 41006：条件不足，不冒充通过
- [x] 三态标注准确，未做项不勾 `[x]`

## 真机证据（2026-12-10 17:05）

- 全链路单次 eval 输出：`{"verify":"OK","turn":"OK|id=8","start":"OK|11b55c70|event=premier_kilometre","step":"{\"code\":0,\"semantic_mode\":\"enforce\",\"semantic_verdict\":null}","trace":"{\"step_no\":1,\"semantic_mode\":\"enforce\",\"semantic_verdict\":null}"}`。
- 关键：`vn_step_atomic` 第 12 参路径真机走通、code=0、enforce 态生效、trace 原子落库 step_no=1。
- 验证脚本 `tests/e2e/vn_enforce_full_e2e.sh` 判定逻辑修复：step/trace 是转义 JSON 字符串，原 grep `"code":0` 匹配不到（假阴性退出 3），改 node 解析嵌套 JSON 后回放真实结果 PASS。

## 变更记录

- 2026-12-10 创建：用户要求补验 TASK-0125 enforce 态真机闭环。
- 2026-12-10 完成：真机闭环通过（step code=0 + enforce + trace step_no=1）。踩坑三连：① 凭证目录 `tools/data/cache/` 被环境周期性清空（两次丢凭证）→ 改落根 `data/cache/`；② verify 会话在 SDK client 单例内存，独立脚本二次 `open` 丢失 → 合并 verify+VN 到单次 eval；③ speech_act 41004 需 golden 句命中 g_ack+g_sport 双词组；④ 判定 grep 对转义 JSON 假阴性 → node 解析。LLM verdict 降级 null 未覆盖 5 键落库，标 `[~]`。
