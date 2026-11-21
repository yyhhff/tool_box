# TASK-0087 P1 修复：跟读评分脱敏落库 + 体检流利度接线点亮

- **状态**：已完成（**真机复测通过 2026-11-21**：跟读几句 → 体检流利度出分 → 报告随跟读变化——P1 验收锚点全过）
- **优先级**：高
- **项目**：french-learner
- **创建日期**：2026-11-21
- **完成日期**：2026-11-21

## 原始需求

用户真机验收复测报："在发音教练读了几句，没有生成新的报告"——根因：跟读评分即时返回不落库（P1），体检聚合输入（dialogue_turns）不含跟读数据。实施 TASK-0080 遗留 P1 方案。

## 需求分析

- **目标**：①跟读评分落库（脱敏：只存数值/时间戳对，不存音频与转写文本——隐私红线）；②体检流利度维度接线点亮（读几句 → 体检流利度出分 → 报告变化）
- **改动点**：routers/pron_coach.py（落库 +96 行）、routers/speaking.py（接线 +18/−10）、app.py（建表钩子 1 行，跨边界理由：listen/speaking 同款先例）、tests
- **涉及数据**：新表 pron_score_logs（content/fluency/stability/overall/band/timings_json 纯 [{start,end}] 数值对/target_word_count/created_at）；UNSURE/low_confidence 不落

## 方案（已确认）

- **实现思路**（夜间章程代行确认）：实现者发现 fluency_from_timings **只消费 start/end 不读词文本**——落库结构即 [{start,end}] 数值对，读回直接接线，全程零文本字段（比预设的"word 填占位"更干净）；失败路径不落库（UNSURE/empty_text）；写前幂等建表兜底（消灭静默丢数据）
- **改动点清单**：4 文件 +368/−10
- **风险与限制**：无时间戳评分（fluency/stability 中性 60）也落库但 timings_json=[]，读回时被 _fluency_of_record 天然跳过；无清理策略（单用户低频无压力）
- **用户确认日期**：2026-11-21（用户现场报缺陷即授权修复）

## 子任务

- [x] 实现：落库 + 接线 + 测试（实现者；错误协议 2 次闭环——测试夹具模块缓存耦合按 test_adaptive 先例修、_fetch 吞 closed-connection 异常静默返回 [] 移至 close 前）
- [x] 父复核全绿（469/469 绿，足迹 5 文件全在白名单）
- [x] french-learner 提交（f2fe0cd）+ 主仓库记录

## 验收标准

- [x] 读几句跟读 → 体检流利度维度出分（接线完成，测试锚点：8 词/3.9s≈123wpm → score=100 status=ok；待用户真机复测）
- [x] timings_json 无任何法语文本（字母串白名单 ⊆ {start,end} + 重音字母 NotRegex 双断言）
- [x] 全量回归全绿（469 例）

## 变更记录

- 2026-11-21 创建（领号 next_id 85→86，提交 8855c08）
- 2026-11-21 P1 修复完成，french-learner 提交 f2fe0cd；隐私断言采用"字母串白名单"（比裸正则更强：法语重音字母连键名位都不可能）；实现者消耗约 243.3 万 tokens
