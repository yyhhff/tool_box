# TASK-0083 french-learner backend 批 4：pronunciation.py + db.py 单元测试

- **状态**：已完成（自测通过：unittest 377/377 合并绿；tmp DB 测试无真机验收环节）
- **优先级**：中
- **项目**：french-learner
- **创建日期**：2026-11-21
- **完成日期**：2026-11-21

## 原始需求

夜班深度巡库优化项 OP-08：pronunciation.py（规则 JSON 加载/校验/缓存降级）+ db.py（tmp DB CRUD/布尔转换）回归护栏。

## 需求分析

- **目标**：读音规则数据底座与数据库层的回归护栏
- **改动点**：backend/tests/ 新增 test_pronunciation.py（42 例）+ test_db.py（88 例）
- **涉及数据**：pronunciation_rules.json 只读；DB 全 tmp（真实库 md5 前后一致双保险）

## 方案（已确认）

- **实现思路**（夜间章程代行确认，依据 docs/night_ops.md §2/§4.3）：INPUT_FILE/_RULES_CACHE/DB_PATH/DATA_DIR 全 mock 重定向；真题库基线硬编码（39 规则/8 分组）作回归护栏，变更需连用例评审；EWMA/streak 断言绑算法常量（调参时有意失败提示同步评审）
- **改动点清单**：仅两个测试文件（1462 行），产品代码零改动
- **风险与限制**："规则匹配函数"不存在（patterns 仅数据透传，匹配在 pron_coach 车道）——改为测透传/校验并 docstring 声明
- **用户确认日期**：2026-11-21（夜间章程代行）

## 子任务

- [x] 实现 unittest 130 例（实现者；开发期自纠 6 处测试侧笔误，每处书面归因一次修正）
- [x] 父复核全绿（discover 377/377 合并绿，足迹仅两个测试文件）
- [x] french-learner 仓库提交（270fdc0）+ 主仓库归档

## 验收标准

- [x] unittest 全绿（377 例合并，自测通过）
- [x] 零真实 data/ 与 yaya.db 读写（md5 双保险 + setUp 已离开真实库断言，自测通过）
- [x] 不修改产品代码（git status 确认，自测通过）

## 变更记录

- 2026-11-21 夜班创建（领号 next_id 82→83，提交 6910338）
- 2026-11-21 实现者交付 + 父复核通过，french-learner 提交 270fdc0；**缺陷/观察 6 项只记录不修**（JSONDecodeError 冗余捕获、list_rules 空串真值判断、get_rule 线性扫描、list_cards 参数序易踩坑、_cefr_index 静默归 0、collect_input_words 静默忽略不进 skipped）；实现者消耗约 164.1 万 tokens
