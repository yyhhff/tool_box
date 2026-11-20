# TASK-0081 annual_report_reader analyzer.py GLM 链路 mock 单元测试

- **状态**：已完成（自测通过：unittest 178/178 合并绿；mock 测试无真机验收环节）
- **优先级**：中
- **项目**：annual_report_reader
- **创建日期**：2026-11-21
- **完成日期**：2026-11-21

## 原始需求

夜班深度巡库优化项 OP-04：analyzer.py 是唯一未测的带读主路径（GLM map-reduce），全 mock 覆盖（零真实 GLM 调用）。

## 需求分析

- **目标**：chat 调用与重试、LLMError、_reduce_prompt 组装、analyze_company/analyze_industry 编排的回归护栏
- **改动点**：tests/ 新增 test_analyzer.py（466 行，24 例）
- **涉及数据**：内存构造页文本；OpenAI client 全 mock + fail-loud 哨兵（真实 create 被调即失败）

## 方案（已确认）

- **实现思路**（夜间章程代行确认，依据 docs/night_ops.md §2/§4.3 + 深度巡库侦察报告）：mock OpenAI client 与 key 解析函数（排除注册表/环境变量副作用）；time.sleep 全局 patch（重试路径免真睡 12s）
- **改动点清单**：仅新增 tests/test_analyzer.py，产品代码零改动
- **风险与限制**：不测不存在的逻辑（章节失败降级占位、单公司失败隔离源码均无，固化为现状）
- **用户确认日期**：2026-11-21（夜间章程代行）

## 子任务

- [x] 实现 unittest 24 例（实现者）
- [x] 父复核全绿（discover 178/178 合并绿，足迹仅 test_analyzer.py）
- [x] git 提交（e5daea0）+ 归档

## 验收标准

- [x] unittest 全绿（178 例合并，自测通过）
- [x] 零真实 GLM 调用（fail-loud 哨兵直证：真实 Completions.create 被调即失败，自测通过）
- [x] 不修改产品代码（git status 确认，自测通过）

## 变更记录

- 2026-11-21 夜班创建（领号 next_id 80→81，提交 46ab09d；v4.1 因 v4.0 待集成 blocked 转 OP-04）
- 2026-11-21 实现者交付 + 父复核通过，提交 e5daea0；**缺陷/观察 4 项只记录不修**（chat except Exception 过宽吞编程错误、48000 硬切可能切在多字节中间、政策块硬编码文本与章节标题不联动、retries=0 消息"失败：None"观感）；实现者消耗约 104.9 万 tokens
