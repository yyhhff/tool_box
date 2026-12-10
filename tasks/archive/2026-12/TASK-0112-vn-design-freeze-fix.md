# TASK-0112 Étrangère 设计冻结修订（B0 id 错配 + consent patterns + 命名残留 + ⑧ flag）

- **状态**：已完成（自测通过；文档修订任务无真机项）
- **优先级**：高
- **项目**：tools/french-learner
- **创建日期**：2026-12-08
- **完成日期**：2026-12-08

## 原始需求

用户同意 P3 架构评审门（TASK-0111）的建议方案：将评审上报的 4 项设计层缺陷打包另起"设计冻结修订"任务，由设计侧改冻结源文档并同步交接卡；并裁定第 4 项 ⑧「忘带材料」本轮改为 `missing_doc` flag 走补件支线。

原话："同意建议方案"（对方案确认问题的回答："确认，按此开工"、"本轮改（推荐）"）。

## 需求分析

- **目标**：修掉冻结源文档中的 4 项缺陷，使 `vn_affinity.json` 有唯一正确数据源、亲密线有可被 `speech_act_match` 消费的同意 patterns，解除 P5 出口条件 B0。
- **改动点**（引用项目地图 `docs/project_content.md`）：
  - `tools/french-learner/docs/VN_CONCEPT_GDD.md`（R1-D 音译、R1-E schema 块、R1.6 consent patterns、⑧ forbidden）
  - `tools/french-learner/docs/VN_HANDOFF.md`（第 3 节规范 id、第 5 节入口、顶部日期）
  - `tools/french-learner/docs/VN_DESIGN_DECISIONS.md`（新增第 9 节裁定记录）
  - `tools/french-learner/docs/VN_ARCH_REVIEW.md`（§6 追加裁定注记，不覆盖原文）
  - 父仓库两张地图索引行
- **涉及数据**（引用数据地图 `docs/data_content.md`）：
  - 设计文档 4 份（只读→本次 GDD/HANDOFF/DECISIONS 变为受控修订）；零代码、不碰 `vn_events.json` / `vn_affinity.json`（仍归编码会话 A）

## 方案（已确认）

> 用户确认日期：2026-12-08

- **实现思路**：精确片段编辑，不重写全文；id 映射以 GDD R1-D 正文 + C.2 参数表（319 行）交叉证据为准，不照抄 R1-E 错误块。三人分工：design-strategist 主笔修订包、engineering-lead 校验 schema 可落地性、quality-lead 校验 consent patterns 可测性；成员只回传内容，主理人单点落盘，防多会话改同一文件。裁定结果记入 DECISIONS 新节；ARCH_REVIEW §6 只追加注记保留审计链。
- **改动点清单**：见上"改动点"。
- **风险与限制**：改冻结文档=改事实基线，漏改一处仍会误导 A 会话 → 改后逐条 grep + 锚点核对；consent patterns 属新增设计创作，尺度冲突时回传用户不擅定；⑧ 改 flag 联动测试策略 §2/§3 断言，在评审文档标注同步。
- **用户确认日期**：2026-12-08

## 子任务

- [x] 领号登记 TASK-0112（next_id 112→113、建任务文件、看板登记）
- [x] 派 `design-strategist` 主笔修订包（B0 schema 块、音译、consent_request patterns、⑧ flag、HANDOFF 同步）——v1→v2→v3 三轮，14 点裁定全对齐
- [x] 并行派 `engineering-lead` 校验 schema 可落地性（7 条裁定）、`quality-lead` 校验 consent patterns 可测性（A1–A7 + 两轮增量）
- [x] 主理人一致性检查，单点落盘四处文档（GDD / HANDOFF / DECISIONS / ARCH_REVIEW）；裁定保留 v3 基线、Yuna 不回滚
- [x] 收尾：逐条验收（6 项全过）、归档、更新地图与看板、提醒 Git

## 验收标准

> `[x]` 已完成并真机验收 / `[~]` 开发完成或自测通过、待真机 / `[ ]` 未完成。本文档任务无真机项，以 `[~]` 表自测通过。

- [~] 验收 1：`grep -E "马侬|吕西|lucie"` 在 `VN_CONCEPT_GDD.md` / `VN_HANDOFF.md` 零命中——自测通过（ARCH_REVIEW 13 处审计举证、DECISIONS 0 处，符合裁定）
- [~] 验收 2：R1-E 7 id = `chloe/anais/ines/yuna/lea/manon/margot`，Léa=1.3/direct、Manon=0.5/written 锚点吻合；390 行归属明确、计数 15；Yuna/Margot 双速结构化为 `advance_mult`+`advance_mult_inner`+`phase_gate(flag_set)`——自测通过
- [~] 验收 3：`consent_request` 双闸 + 独立 `npc_agreement_pool`（15 条、只收 agree_text_id）+ golden 正/反/边界各 ≥3 组，组名 `g_intent/g_request` 零 `g_ask_consent` 残留——自测通过
- [~] 验收 4：⑧ 改为 `branch_on_match`/`missing_doc`/`route: supplement_doc`，fail-closed 优先级、升 `affinity_config_version`、烟雾第 7 条升【硬】均已写入——自测通过
- [~] 验收 5：零代码改动；`VN_VISUAL_BIBLE.md`、`VN_ARCHITECTURE.md` 未改；`vn_events.json`/`vn_affinity.json` 不存在——自测通过
- [~] 验收 6：任务文件归档 `tasks/archive/2026-12/`、看板状态同步、两张地图索引行更新——自测通过

## 变更记录

- 2026-12-08 创建；领号 112，写回 113；用户裁定 ⑧ 本轮改 flag
- 2026-12-08 终校裁定：保留 design-strategist v3 基线（Yuna `flag_set`/`yuna_sincere` 不回滚）；`[2,5]` 上界疑点保留原值、记 P4 开放项
- 文档修订任务无真机验收项，验收三态均标 `[~]` 自测通过，不勾 `[x]`
