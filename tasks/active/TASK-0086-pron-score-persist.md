# TASK-0086 P1 修复：跟读评分脱敏落库 + 体检流利度接线点亮

- **状态**：进行中
- **优先级**：高
- **项目**：french-learner
- **创建日期**：2026-11-21
- **完成日期**：

## 原始需求

用户真机验收复测报："在发音教练读了几句，没有生成新的报告"——根因：跟读评分即时返回不落库（P1），体检聚合输入（dialogue_turns）不含跟读数据。实施 TASK-0080 遗留的 P1 方案。

## 需求分析

- **目标**：①跟读评分落库（脱敏：只存数值/时间戳对，不存音频与转写文本——隐私红线）；②体检流利度维度接线点亮（用户读几句 → 体检流利度出分 → 报告有变化）
- **改动点**：backend/routers/pron_coach.py（评分成功时落库）、backend/routers/speaking.py（timing_records 接线）、新表 pron_score_logs（本模块自建）
- **涉及数据**：pron_score_logs（数值+[{start,end}] 数值对，零文本零音频）

## 方案（已确认）

- **实现思路**（夜间章程代行确认，依据 TASK-0080 P1 方案 + 用户现场反馈）：
  1. 新表 pron_score_logs（pron_coach 模块 init 自建）：user_id/content/fluent?/stability/overall/timings_json(纯 [{start,end}] 数值对)/created_at；low_confidence/UNSURE 不落（无效样本）
  2. routers/pron_coach.py 评分端点成功路径落库
  3. speaking.py：timing_records 从 pron_score_logs 读 timings_json → fluency_from_timings 接线点亮（纯函数已单测就绪）
- **改动点清单**：routers/pron_coach.py、routers/speaking.py、tests 同步
- **风险与限制**：隐私红线"只存数值不存文本/音频"严格执行（测试断言 timings_json 无词文本）
- **用户确认日期**：2026-11-21（用户现场报缺陷即授权修复）

## 子任务

- [ ] 实现：落库 + 接线 + 测试（实现者）
- [ ] 父复核全绿（461+）
- [ ] french-learner 提交 + 主仓库记录

## 验收标准

- [ ] 读几句跟读 → 体检流利度维度出分（不再降级）
- [ ] timings_json 内无任何法语文本（隐私断言）
- [ ] 全量回归全绿

## 变更记录

- 2026-11-21 创建（领号 next_id 85→86）
