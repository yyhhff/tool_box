# TASK-0131 VN S9 真机补验 4.3/4.5/4.7（跨 owner / 同意双闸 / 匿名闸门）

- **状态**：已归档（4.3/4.7 真机全通过；4.5 仅受控 state `[~]` 非真机 UI，作为遗留项随档保留）
- **优先级**：高
- **项目**：tools/french-learner
- **创建日期**：2026-12-10
- **完成日期**：2026-12-11

## 原始需求

用户 2026-12-10 选「按计划继续 yaya」，在文档同步 / 真机补验 4.3/4.5/4.7 / 发布 P5 三项中勾选了全部。按依赖排序：P5 经 md5 对账确认早已上线（无需发布）→ 本任务做真机补验 → 最后文档同步。

## 需求分析

- **目标**：补验 `docs/VN_S9_MANUAL_RUNBOOK.md` 标 `[~]` 的三项闸门，把 TASK-0122 遗留的真机项打满。
- **改动点**（引用项目地图）：
  - `tools/french-learner/tests/e2e/` 新增补验脚本
  - `docs/VN_S9_SECOND_EMAIL_RUNBOOK.md`（陈旧前提已修正）
- **涉及数据**（引用数据地图）：云库 `vn_runs`/`vn_trace`（owner_id 隔离）；两受邀邮箱 `iayuhg@qq.com`(A) / `2273508857@qq.com`(B)。

## 方案（已确认）

> 用户 2026-12-10 AskUserQuestion 勾选三项即确认。

- **实现思路**：
  1. 前置已实测：线上 SW v15、P5+enforce 已上线（6 文件 md5 逐字节一致）；41008 靠 `auth.uid()`、vnState 靠 `owner_id` eq，可 RPC 直调不依赖 UI ref；`getCloud()` 单例 → A/B 必须分 tab。
  2. 阶段 A（tab1）：verify A → vn_start 建 A_run，落盘 run_id + uid。
  3. 阶段 B（tab2）：verify B → 用 A_run_id 调 vnState（应看不到）+ vn_step_atomic（应 41008）→ 用自己的 run 正常 step（应成功）。
  4. 4.5 同意双闸：用受控 state_json（gate=consent_L2_L3/L3_L4）直调 step，验证池内句通过 / 自由句 41006；属非真机 UI 补充项标 `[~]`。
- **风险与限制**：
  - 需 A、B 两个受邀邮箱各一次验证码；小时级发码频控（≤5/h）。
  - 证据只记 URL path + 状态码 + code，不记 token/cookie/验证码（隐私红线）。
  - agent-browser daemon 会因代理端口变化重启（tab 回 about:blank、SDK 丢失）；脚本必须单次调用内完成 open→wait networkidle→落点校验→eval，且等待 CDN SDK 就绪。

## 子任务

- [x] 领号登记（本文件 + next_id 131→132 + 看板）
- [x] 只读调研：线上版本（P5/enforce 已上线）、41008/41006 SQL 实现、多 tab 能力
- [x] 修正补验手册陈旧前提（P5 未发布/P4 → 已上线 P5+enforce）
- [x] 写 vn_gates_a.sh / vn_gates_b.sh / vn_gates_anon.sh 补验脚本
- [x] A/B 发码 + 真机跑 4.3/4.7（跨 owner + 匿名 + B 自身推进）— A_run=dab83e8…、B 验码 OK、self code=0
- [~] 4.5 同意双闸（受控 state 直调，非真机 UI）
- [x] 收尾：任务卡、看板、经验、两仓提交推送

## 验收标准

> `[x]` 真机通过 / `[~]` 开发完成或自测、待真机 / `[ ]` 未完成。真机未验不得勾 `[x]`。

- [x] `[真机]` 4.3：B 读 A run 看不到（blocked=true）+ B 写 A run 返回 41008「无权访问这份存档」+ A 数据不变（owner_id 隔离，B 侧直调被 SQL 层拦）。证据：`vn_gates_b.sh` 阶段 B 结果 s43_read.blocked=true / s43_write.code=41008。
- [x] `[真机]` 4.7 匿名：未登录状态直调 `vn_step_atomic` 被拒（SQL 层 `DATABASE_42501 permission denied for function`，等价强于业务层 41008）。证据：`vn_gates_anon.sh` logged=false / code=DATABASE_42501。
- [x] `[真机]` 4.7 伪造身份：B 写 A run 41008（同 4.3 写证据）。
- [x] `[真机]` 4.7 B 自身推进：重发 B 码（166030）跑修好的 `vn_gates_b.sh`，verify OK + insert 真实法语 turn + start（premier_kilometre）+ step `code=0`。证据 s47_self.code=0 / event=premier_kilometre。首轮 41003 系脚本证据 bug（`bonjour` 不匹配幕 pattern），修为合法法语句 + required_pattern_id + 真实 dialogue_turn id 后通过。
- [~] `[非真机UI]` 4.5：同意双闸池内句通过、自由句 41006（reason 枚举）；受控 state 直调注明非真机 UI 则 `[~]`。
- [x] 文档手册陈旧前提已修正（P5 已上线 + SW v15，md5 对账为据）
- [x] 三态标注准确，未做项不勾 `[x]`

## 真机证据摘录（2026-12-10）

```
阶段B（vn_gates_b.sh 192590，B=2273508857@qq.com）：
{"verify":"OK","uid":"?",
 "s43_read":"{\"code\":\"-\",\"blocked\":true,\"msg\":\"-\"}",
 "s43_write":"{\"code\":\"41008\",\"msg\":\"无权访问这份存档\"}",
 "s47_anon":"ANON_SEPARATE",
 "s47_self":"{\"code\":\"41003\",\"msg\":\"语言证据缺失\"}",  ← 脚本证据 bug，已修
 "s45_free":"DEFERRED_TO_CONSENT_SCRIPT"}
判定：4.3 读隔离 PASS / 4.3·4.7 写41008 PASS。首轮 self=41003 系脚本证据 bug。

阶段B复跑（vn_gates_b.sh 166030，B 已是老用户 isExistingUser=true）：
{"verify":"OK",
 "s43_read":"{\"blocked\":true}","s43_write":"{\"code\":\"41008\"}",
 "s47_self":"{\"code\":\"0\",\"event\":\"premier_kilometre\"}"}
判定：4.3 读隔离 PASS / 写41008 PASS / 4.7 B自身推进 PASS(code=0)。

匿名（vn_gates_anon.sh，伪造 run_id）：
{"logged":"false","step":"{\"code\":\"DATABASE_42501\",\"msg\":\"permission denied for function vn_step_atomic\"}"}
判定：4.7 匿名写被拒 PASS。

排障链（已修入脚本）：
1) tab new 未导航 → 加落点校验 + 重开；2) domcontentloaded SDK 未就绪 → networkidle + WorkBuddyCloud 轮询；
3) verify 报 User not exist → B 新用户 isExistingUser 应为 false，发码脚本原写死 true（已从 sessionStorage 读回真实值）；
4) apiRequest 把 41008 吞成 null+toast → 匿名取证改 rpcCall 直调。
```

## 变更记录

- 2026-12-10 领号 131；调研确认 P5 早已上线（md5 逐字节一致）、41008/41006 可 RPC 直调、agent-browser 支持多 tab；修正补验手册陈旧前提。
- 2026-12-10 真机跑通 4.3 读隔离+写41008、4.7 匿名42501；新增 vn_gates_anon.sh；修复 otp_resilient.sh 的 isExistingUser 硬编码 bug、vn_gates_b.sh 的导航/SDK就绪/证据构造/错误吞掉四类问题。
- 2026-12-10 重发 B 码补验 4.7 self：修 otp_resilient.sh 的 send 也加固落点校验+networkidle+SDK 轮询（发码一次成功），B 已是老用户 isExistingUser=true 正确读回；vn_gates_b.sh self code=0/event=premier_kilometre，4.3/4.7 全部真机 PASS。
- 2026-12-11 归档裁定：4.3/4.7 真机项已打满；4.5 同意双闸仍只有受控 state 直调（非真机 UI），按三态纪律保留 `[~]` 并随任务归档，若后续要求真机 UI 需另领号补验。
