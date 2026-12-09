# TASK-0123 前端「更多 → 路线图」接入 Étrangère 剧情线建设里程

- **状态**：已完成（真机验收通过，线上 v11 生效）
- **优先级**：中
- **项目**：tools/french-learner
- **创建日期**：2026-12-09
- **完成日期**：2026-12-09

## 原始需求

> 前端看：更多-路线图

用户在前端「更多 → 路线图」入口查看后，确认要把刚做的 Étrangère 剧情线建设里程图接入该页面，与学习主线并列展示，让面客能看到剧情线的建设进度。

## 需求分析

- **目标**：前端 roadmap 页面在学习主线（v1.0→v4.1）下方新增「Étrangère 剧情线」分区，展示已建成 4 阶段 + 后续计划，保持面客温和文案、无任务号/技术黑话/施压日期。
- **改动点**（引用项目地图 `docs/project_content.md`）：
  - 数据源唯一维护点 `backend/common.py` 新增面客剧情线常量
  - `content_pipeline/export_static_data.py` 白名单导出 → `static-data.js`
  - `js/api.js` 的 `roadmapData()` 带上剧情线数据
  - `js/views/growth.js` 的 `renderRoadmap()` 追加分区渲染
  - `styles.css` 补分区样式；`index.html` 容器沿用 `roadmapWrap`
- **涉及数据**（引用数据地图 `docs/data_content.md`）：
  - 只读公开投影，无数据库改动；复用 `/api/roadmap` 单点

## 方案（已确认）

> 2026-12-09 会话中用户在 AskUserQuestion 选择「接入剧情线建设里程图（推荐）」，确认后动手。

- **实现思路**：剧情线建设里程面客化——`VN_BUILD_ROADMAP.md` 的 4 已建成 + 4 后续阶段，转成 8 个里程碑节点（status done/active/planned），文案去 TASK 编号、去 SQL/RPC/golden 等技术黑话，planned 项不填日期不施压。维护点唯一（后端常量），经生成脚本产出静态数据，前端只读渲染，与学习主线共用 `.rm-node` 视觉。
- **改动点清单**：
  - `backend/common.py`：新增 `VN_ROADMAP_DEFS`（8 节点）
  - `content_pipeline/export_static_data.py`：build() 导出 `vnRoadmapDefs`
  - 重跑生成脚本 → `frontend/js/generated/static-data.js`
  - `backend/routers/roadmap.py`：`/api/roadmap` 响应带 `vn_items`（线上完整后端模式走它）
  - `js/api.js`：`roadmapData()` 带 `vn_items` + `STATIC_GET` 命中
  - `js/views/growth.js`：`renderRoadmap()` 主线后追加剧情线分区
  - `styles.css`、`index.html`、`sw.js`（v10→v11）、全部 `?v=10`→`?v=11`
  - 双副本 `js/` 与 `frontend/js/` 逐字节同步
- **风险与限制**：
  - 本项目真实被 serve 的是 `deploy_workbuddy/frontend/`，改完必须同步，线上核验以 `frontend/` 为准（TASK-0121 教训）
  - 发布必带完整 Python 参数：`language=python / installCmd=pip install -r requirements.txt / startCmd=python serve.py / port=8000`
  - 剧情线 planned 节点是开发计划，不承诺用户日期，避免施压
- **用户确认日期**：2026-12-09

## 子任务

- [x] 探查数据链路与双副本结构
- [x] 领号登记
- [x] 后端常量 + 生成器 + 后端 router
- [x] 前端 api/growth/styles/版本 + 双副本同步
- [x] 本地测试（Node 双副本 180/180、Python 32/32）
- [x] 用户确认后发布 + 线上核验 + 归档

## 验收标准（最终口径：4 节点，1 可玩 + 3 规划）

- [x] `/api/roadmap` 与静态投影都返回剧情线数据，4 节点（1 done + 3 planned，无 active）
- [x] 前端 roadmap 页主线下方出现「Étrangère · 剧情线」分区，节点文案无 TASK 号/技术黑话，planned 无日期，无「已点亮 X/8」误导计数
- [x] Node 测试双副本各 180/180、Python 32/32 全绿；双副本 md5 一致；`?v=11` 与 SW v11 就位
- [x] 发布后线上核验：health 完整后端、`/api/roadmap` 200 且剧情线 4 节点命中、SW v11、`main.js?v=11`
- [x] 真机（登录态）打开路线图：剧情线分区显示「和她们聊聊·已上线·现在能玩」+ 3 个「规划中」，刷新后重开仍正常

## 变更记录

- 2026-12-09 领号（next_id 123→124）；探查数据链路完成：`backend/common.py ROADMAP_DEFS` → `export_static_data.py` → `static-data.js` → `api.js roadmapData()` → `growth.js renderRoadmap()`；双副本当前一致。
- 2026-12-09 用户反馈"章节命名误导/地基不该面客化"，方案从 8 节点（4 已建成含内部地基 + 1 active + 3 planned）改为 4 节点（1 已上线可玩 + 3 规划中），去掉"序章/第一章"章节式命名与"已点亮 4/8"计数，文案只用真实场景（咖啡馆/面包店/问路）。同步改 `VN_ROADMAP_DEFS`、前端计数口径、Node/Python 测试断言。
- 2026-12-09 根治生成器隐藏坑：原生成器不产 `vnDefs`（TASK-0114 手工注入），重跑会覆盖丢失；抽取 `data/input/vn_defs.json` 为唯一源，生成器读取它，重跑可复现且 vnDefs 逐字节一致。
- 2026-12-09 修复线上 `/api/roadmap` 500：`common.py` 的 `__all__` 漏了 `VN_ROADMAP_DEFS`，router 星号导入拿不到导致 NameError；加入 `__all__` 并补 router 实测（从 500→200）。
- 2026-12-09 发布两轮（首轮修 500 后重发），线上核验全绿；真机登录态目视验收通过并截图 `data/cache/vn-roadmap-realdevice.png`。归档。
