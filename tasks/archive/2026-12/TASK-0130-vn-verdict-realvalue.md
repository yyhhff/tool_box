# TASK-0130 VN 语义 verdict 真值补验与验收脚本去放水

- **状态**：已完成（代码侧修复 + 验收闭环通过；verdict 5 键真值受平台侧 LLM 不可用阻塞，如实标注 `[~]`）
- **优先级**：高
- **项目**：tools/french-learner
- **创建日期**：2026-12-10
- **完成日期**：2026-12-10

## 原始需求

用户对 TASK-0129 复盘（"复盘遇到的问题，有没有彻底解决"）后明确指令：**"修，并跑验收"**。指向上一轮复盘中两处"不能说彻底"的遗留：
1. VN enforce 真机虽通过（code=0/ENFORCE/trace 落库），但 `semantic_verdict=null`（LLM 降级），**TASK-0125 核心目标"5 键 verdict 真值落库 + ±1 微调"没有实测证据**；
2. 验收脚本判定放水：只验 `verify=OK + code=0 + mode=enforce`，verdict=null 也报 PASS。

## 需求分析

- **目标**：
  1. 定位 verdict=null 真因（3.5s 超时 / LLM 返回非 5 键 / evidence 子串校验拒绝 / 字段抓取错位），区分"产品逻辑缺陷"与"偶发降级"。
  2. 修复确属缺陷的部分（产品逻辑或脚本判定，取最小完整改动）。
  3. 端到端真机重跑一次，拿到 verdict 真值证据 + 脚本 exit 0，把 TASK-0125 核心目标打满。
- **改动点**（引用项目地图 `docs/project_content.md`）：
  - `tools/french-learner/tests/e2e/vn_enforce_full_e2e.sh`（判定去放水 + 诊断输出）
  - 可能涉及 `deploy_workbuddy/frontend/js/vn_semantic.js`（视诊断结论，最小化）
- **涉及数据**（引用数据地图 `docs/data_content.md`）：云库 `vn_trace.response_json`；线上站点应用 `yaya-french`。

## 方案（已确认）

> 用户 2026-12-10 "修，并跑验收" 即对本轮方案拍板。

- **实现思路**：
  1. 阶段 1（只读诊断，登录会话内）：verify 登录后同一次 eval 内直调 `llmText` 拿原始 raw + 真实耗时 + `parseVerdict` 结果，判定 null 根因。
  2. 阶段 2（最小修复）：若 LLM 正常返回 5 键但脚本抓取错位 → 修脚本字段；若偶发超时 → 评估是否调整超时（产品改动需谨慎，不改线上行为则只修脚本重试/判定）；若 parse 校验拒绝 → 看是否被 prompt/子串约束卡住。
  3. 阶段 3（端到端验收）：用 golden 句重跑 `vn_enforce_full_e2e.sh`，判定加 verdict 真值校验，拿到 exit 0。
- **改动点清单**：
  - `vn_enforce_full_e2e.sh`：判定加 verdict 5 键校验 + 诊断字段输出
  - 视诊断：可能微调 `vn_semantic.js`（超时/prompt），红线是不改变 enforce 语义与线上行为
- **风险与限制**：
  - LLM 调用消耗少量积分、耗时 0–4s，可能偶发超时/返回不稳定；verdict 真值取决于 LLM 当次返回。
  - 发码受服务端频控（10min≤3 / 1h≤5），脚本纪律：只发一次、429 即退、不重试。
- **用户确认日期**：2026-12-10

## 子任务

- [x] 领号登记（本文件 + next_id 130→131 + 看板）
- [x] 发码 → 用户给码 → 登录会话内诊断 LLM raw/耗时/parse（定位 null 根因）
- [x] 最小修复（脚本判定去放水 + verdict 5 键显式判定；凭证落点根治到用户主目录双写）
- [x] 端到端真机重跑 exit 0（闭环 PASS；verdict=NULL 系平台侧 LLM 不可用）
- [x] 收尾：任务卡、看板、经验、两仓提交推送

## 验收标准

- [x] `[真机]` 定位 verdict=null 根因：`diag={ms:408, llm_err:"暂时没有可用的模型", raw:null}` → 平台侧 `sdk.llm.models.list()` 无可用模型，非超时/非 parse/非 evidence（17:55 真机实证）
- [x] `[真机]` 脚本判定不再放水：判定输出新增 `verdict=FULL|PARTIAL|NULL` 显式档 + 5 键校验；回放 verdict=null 用例输出 `verdict=NULL`（不再冒充通过）
- [x] `[真机]` 端到端重跑 exit 0：verify=OK / turn id=11 / start event=premier_kilometre / step code=0 / semantic_mode=enforce / trace step_no=1 落库；verdict=NULL 系平台侧 LLM 不可用（LLM 侧不可控，如实标注）
- [x] `[真机]` 凭证落点根治实证：主目录 `~/.yaya_otp_pending.json` + 仓库 cache 双写回退；本轮主目录凭证被清、脚本从回退路径读到并跑通
- [ ] `[~]` verdict 5 键真值落库：受限于平台侧无可用模型，代码侧不可修；待平台 LLM 恢复可用后补验
- [ ] `[~]` 跨 owner 41008 / 同意双闸 41006：条件不足，不冒充通过
- [x] 三态标注准确，未做项不勾 `[x]`

## 变更记录

- 2026-12-10 创建：用户"修，并跑验收"，补 TASK-0129 两处遗留。
- 2026-12-10 诊断+修复+验收：真因=平台 LLM 无可用模型（ms=408 非超时）；修脚本判定去放水 + 凭证落主目录双写根治；端到端 exit 0 闭环 PASS，verdict=NULL 如实标注为平台侧不可控。
