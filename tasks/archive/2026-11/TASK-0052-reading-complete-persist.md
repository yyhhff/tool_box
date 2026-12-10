# TASK-0052 阅读完成落库 + 成长页阅读卡真实数据

- **状态**：已完成
- **优先级**：高
- **项目**：tools/french-learner
- **创建日期**：2026-11-20
- **完成日期**：2026-11-20

## 背景

UX_PROGRESS_PLAN P0 收尾：成长页"阅读"卡是最后一块占位空卡（"记录功能慢慢来"）。本任务让阅读行为真实落库并可视化。

## 方案

- **判定口径**：内容超一屏的短文 → 滚动到文末（bottom-24px 阈值）自动标记；不足一屏的短文 → 打开后停留 8 秒视为读完（切换文章即取消计时）。不设"标记完成"按钮，零打断
- **幂等**：服务端 `reading_logs` 表 UNIQUE(user_id,text_id) + INSERT OR IGNORE；前端另加会话内 reportedIds 防重复 POST，失败回滚可重试
- **文案**：首次记入温和提示"读完了，这一篇已经记下 🌱 已读 N 篇"；成长卡空态"读完第一篇短文，这里就会留下小脚印"

## 改动点

- `backend/db.py`：reading_logs 表 + `mark_text_read` / `count_read_texts` / `last_read_text`；get_profile stats 增 `read_count` / `last_read`
- `backend/app.py`：`POST /api/input/texts/{text_id}/complete`（404 校验 + 幂等返回 first_time/read_count）
- `frontend/app.js`：state.read 增 reportedIds/_dwellTimer；init 挂 readBody scroll 监听；showReadDetail 加 8s 停留计时；markReadComplete；renderGrowth 阅读卡真实数据
- `frontend/styles.css`：阅读页高度链锁定——`.read-grid` 加 `grid-template-rows:minmax(0,1fr)`（与 chat 网格同款修复），左栏 text-list / 右栏本篇生词面板内部滚动，read-h/read-note/collect-all flex-shrink:0
- `frontend/index.html`：css v28 / js v31

## 验收（真机全过）

- [x] API：首次 first_time:true→重复 false（幂等）→ 未知文本 40401；profile 聚合 read_count/last_read 正确
- [x] UI：长文《环境保护》滚动到文末 → "已读 4 篇"提示；短文《问路》停留 8s → 提示触发
- [x] 成长卡：已读篇数 + 最近《环境保护》(B2)；清空后空态文案正确
- [x] 阅读页修复后：readBody 真溢出（sh>ch）、pageScroll=0、三栏内滚正常
- [x] 测试数据已清理（4 行 DELETE，profile 恢复真实 0 起点）
