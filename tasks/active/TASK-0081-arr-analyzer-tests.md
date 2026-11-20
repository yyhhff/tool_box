# TASK-0081 annual_report_reader analyzer.py GLM 链路 mock 单元测试

- **状态**：进行中
- **优先级**：中
- **项目**：annual_report_reader
- **创建日期**：2026-11-21
- **完成日期**：

## 原始需求

夜班深度巡库优化项 OP-04：analyzer.py 是唯一未测的带读主路径（GLM map-reduce），全 mock 覆盖（零真实 GLM 调用）。

## 需求分析

- **目标**：chat 调用与重试、LLMError、_reduce_prompt 组装、map-reduce 编排的回归护栏（全部 mock OpenAI client）
- **改动点**：tools/annual_report_reader/tests/ 新增 test_analyzer.py
- **涉及数据**：构造 extractor 输入（内存页文本），零网络零计费

## 方案（已确认）

- **实现思路**（夜间章程代行确认，依据 docs/night_ops.md §2/§4.3 + 深度巡库侦察报告）：mock OpenAI client（chat.completions.create 返回构造响应）；排除 _key_from_registry/_resolve_api_key（读注册表改环境变量副作用）
- **改动点清单**：仅新增 tests/test_analyzer.py，不改产品代码
- **风险与限制**：红线 2——任何真实 GLM 调用都不允许（mock 失效即失败设计）
- **用户确认日期**：2026-11-21（夜间章程代行）

## 子任务

- [ ] 实现 unittest（实现者）
- [ ] 父复核全绿（与既有 154 例合并）
- [ ] git 提交 + 归档

## 验收标准

- [ ] unittest 全绿（合并 154+ 例）
- [ ] 零真实 GLM 调用（fail-loud 设计自证）
- [ ] 不修改产品代码

## 变更记录

- 2026-11-21 夜班创建（领号 next_id 80→81；v4.1 因 v4.0 待集成 blocked，转 OP-04）
