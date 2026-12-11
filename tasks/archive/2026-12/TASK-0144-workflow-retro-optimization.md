# TASK-0144 复盘优化机制化（O1–O6）

- **状态**：已完成（清单/契约/门禁脚本落盘，门禁正反向自测通过；纯流程机制，无真机项）
- **优先级**：高
- **项目**：tool_box 全局
- **创建日期**：2026-12-11
- **完成日期**：2026-12-11

## 原始需求

用户 2026-12-11：「按复盘结果session-retro-2026-12-11.md进行优化」。复盘给出 O1–O6 六条对策，但散落在日志/MEMORY，下次会话未必读到。

## 需求分析

- **目标**：把 O1–O6 从经验文字变成「开工前必读清单 + 云端契约表 + 发布前可跑门禁」，减少平台坑反复踩、云迁移列表式返工、验证倒置、上下文重建成本。
- **改动点**（引用项目地图 `docs/project_content.md`）：
  - `docs/workflow-checklist.md`（新增）：三段式清单（开工前 / 上云前 / 发布与交接前）
  - `AGENTS.md`：第 1 步前增加一行必读指针
  - `docs/lessons.md`：合并 2–3 条跨项目通用经验
  - `tools/french-learner/docs/CLOUD_CONTRACT.md`（新增）：前端 rpcCall ↔ 云端对象契约表
  - `tools/french-learner/scripts/preflight_check.py`（新增）：发布前静态门禁
  - 两张地图：只加索引行
- **涉及数据**（引用数据地图 `docs/data_content.md`）：不新增业务数据，契约表中的云端对象已存在。

## 方案（已确认）

- **实现思路**：文档机制化 + 一条可执行的静态门禁脚本；不改业务逻辑、不发布。
- **改动点清单**：见上。
- **风险与限制**：静态检查只能抓版本/契约漂移，抓不到真机 UI 问题；真机验收仍需单独做。
- **用户确认日期**：2026-12-11（选项 A 全部机制化）

## 子任务

- [x] 1. 新建 `docs/workflow-checklist.md`（O1/O4/O5/O6 可勾选清单）
- [x] 2. `AGENTS.md` 加开工前必读一行
- [x] 3. 新建 `tools/french-learner/docs/CLOUD_CONTRACT.md`（8 个 rpcCall + 1 个 is_invited 直调 = 9 个 RPC 契约）
- [x] 4. 新建 `tools/french-learner/scripts/preflight_check.py`（双副本 md5 / SW 版本 / rpcCall 契约）
- [x] 5. `docs/lessons.md` 合并通用经验
- [x] 6. 门禁脚本正例 + 反例自测，地图/看板/任务卡收口

## 验收标准

- [x] 清单/契约/脚本均落盘，`AGENTS.md` 指针可读
- [x] `python scripts/preflight_check.py` 在当前代码通过（退出 0）
- [x] 人为破坏一处 md5 或 `?v=` 后脚本报错（退出非 0），恢复后再次通过
- [x] 两张地图只更新索引行；任务卡归档、看板更新；提醒 Git

## 变更记录

- 2026-12-11 创建（领号 0144）
- 2026-12-11 收口：门禁脚本检查范围限定为运行时文件（排除 `tests/`，测试文件不参与 serve）；正例 PASS，反例改坏 `index.html?v=` 退出 1 并同时抓到 md5 不一致，恢复后复验 PASS。实际 RPC 调用点为 8 个 rpcCall + 1 个直调，比方案估算少。
