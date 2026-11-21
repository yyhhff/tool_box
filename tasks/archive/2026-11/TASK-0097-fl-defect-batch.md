# TASK-0097 french-learner 缺陷清单修复批（分支 ref-fixes）

- **状态**：已完成（自测通过：全量 515/515 绿；纯函数兜底行为无真机验收环节；已合并 main）
- **优先级**：中高
- **项目**：french-learner
- **创建日期**：2026-11-22
- **完成日期**：2026-11-22

## 原始需求

TASK-0075/0076 缺陷清单（分支即授权，用户 2026-11-21 指示"任务不等待批准，分支上自行决策"）——挑无车道冲突、有测试护栏的行为增强项修复。

## 修复清单（5 项，全部 fl 主工作区无并行现场文件）

| # | 缺陷（TASK-0075/0076 记录） | 修复设计 |
|---|------------------------------|----------|
| 1 | grade 未知 answer id 抛 KeyError → 500 | 兜底：未知 id 计为答错并在 detail 标注"未知题号"，不抛异常 |
| 2 | grade 缺 answer_idx 抛 KeyError | 兜底：缺 answer_idx 按未作答计（scored=false 语义） |
| 3 | answers 不去重 → rate 可能 >1 | 同一 id 重复提交取最后一次（后写覆盖语义）+ detail 去重 |
| 4 | schedule rating 无范围校验（0/负数走忘记、≥5 走记得） | API 层校验：rating ∉ [1,4] → ApiError 40001 中文提示（pron_coach docstring 声明 rating∈{1,2,3,4}） |
| 5 | translate_to_zh 死分支清理（cursor<len(parsed) 不可达） | 删除死分支（无行为变化，卫生） |

**不做**：_reply_cursor 加锁（并发场景实测无压力，改动需评审并发语义——留观察）；recast_of 空串语义（产品决策）；weak_skill 空作答语义（产品决策）。

## 方案（已确认）

- **实现思路**（夜间章程代行确认，分支即授权）：grade 兜底语义"宽容计错"（不炸不掩盖）+ schedule 入口校验（API 层 40001）+ 死分支卫生；每项修复配套用例更新/新增（原"固化现状"用例按新行为改写并注明）
- **改动点清单**：backend/assessment.py、backend/routers/assessment.py 或对应 router（schedule 校验）、backend/translate 相关（ai.py 死分支）、tests 同步
- **风险与限制**：grade 兜底改变"抛 KeyError"现状——既有固化用例按新行为改写（docstring 注明 TASK-0097）；分支可回退
- **用户确认日期**：2026-11-22（分支即授权）

## 子任务

- [x] 实现 5 项修复 + 用例同步（实现者：4 项代码修复 + schedule 校验经源码核实改判为"API 层已在校验，端点用例收口"——源码核查改判如实记录）
- [x] 父复核全绿（worktree 515 + 主工作区 515 双确认）
- [x] worktree 提交（e791a45）+ 集成 main（ff）+ 归档记录

## 验收标准

- [ ] 全量回归全绿（469+ 更新）
- [ ] 5 项各有修复验证用例
- [ ] 不碰并行车道文件

## 变更记录

- 2026-11-22 创建（领号 next_id 96→97，提交 4b22fc6）
- 2026-11-22 修复批完成：515/515 绿（净增 10 用例）；实现者修正任务文件登记笔误（rating∈{1,2,3,4} 实为 srs.py docstring 声明，非 pron_coach）；schedule 校验源码核查改判（API 层 wave0 起已在位，端点用例收口）；实现者消耗约 233.2 万 tokens
