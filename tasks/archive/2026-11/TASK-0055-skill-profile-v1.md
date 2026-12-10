# TASK-0055 水平画像 v1（skill_events + EWMA + 五维卡）

- 日期：2026-11-20
- 状态：已完成归档

## 需求（UX_PROGRESS_PLAN §4E/§5.4）
画像是"练习侧写"非官方 CEFR 判定；7 维采集、5 维展示；五维全部由真实行为推导、零硬编码；不显示绝对等级施压。

## 实现
- **表**：`skill_events`（id/user_id/skill/delta/source/source_id/created_at）+ `skill_profile`（PK user_id+skill，level_estimate/score/prev_score/trend/updated_at）
- **懒计算**（§6 风险3）：5 个提交端点只写事件流水；`GET /api/profile/skills` 读时全量重放 EWMA → upsert 快照；算法调整后 rebuild 自愈
- **EWMA**：`score=(1-α)*old+α*event`，α 按来源可信度：placement .8 / exam .6 / input .3 / review .25 / chat .15；首事件直接取值
- **事件源**（5 类）：
  - chat：speaking 70/55（纠错降分）、fluency 65、grammar 65/45（is_correction）
  - review：rating≥3 → memory 75/vocab 70，否则 40/45
  - reading complete：按篇目 CEFR 55-85 映射 reading，vocab 取 -8
  - placement（仅首次落库）：rate×100 锚定全部 7 维
  - exam：按试卷 section 得分率（只算 scored 题）→ 听力→listening / 阅读+观点逻辑→reading / 词汇语法→vocab+grammar / 书面→grammar / 口语→speaking+fluency
- **trend** v1 简化：最终 score vs 最后事件前 score，±2 阈值 → up/down/flat
- **level_estimate**：<40 A1 / <55 A2 / <70 B1 / <85 B2 / else C1（仅展示，不改 cefr_level 本体）
- **前端**：成长页 `.skill-card`（grid-column:1/-1 独占行）：词汇=0.7·vocabulary+0.3·memory、口语=0.6·speaking+0.4·fluency 融合；箭头只有 ↑/→（down 显示 →，不施压）；空态"完成一次定级、对话或阅读，画像会慢慢成形 🌱"；js v34/css v30

## 顺带修复（真机验收发现）
`.view` 只有 `flex:1;min-height:0` 无 overflow——growth 页加了画像卡后内容超高，flex 压缩容器导致内容溢出与页脚**视觉重叠**（页脚文字穿透进度条）。修复：`.view{overflow-y:auto}` 统一内部滚动 + `#viewChat,#viewRead` 显式 `overflow:hidden`（内部已锁）+ `.foot{flex-shrink:0}`。三视图回归全过。

## 验收
- EWMA 手算核对全链吻合：vocab 54→62→70=62.8 ✓、listening 62→75=69.8 ✓、fluency 65→62 判 down ✓、chat 纠错 45 拉低 grammar 基线 ✓
- 真机：五维卡五行渲染正确、融合分正确（词汇 64=0.7×62.8+0.3×65.2 ✓、口语 61 ✓）；页脚重叠修复后截图干净
- 回归：chat 三栏等高 [151,497] / read / assess pageScroll=0
- 测试数据已清理（skill_events 17/reading_logs/dialogue_turns 10/noir 卡/xp 归零），恢复真实 0 起点

## 备注
- exam 的 items 无 section 字段，app.py 用 paper.questions 建 qid→section 映射
- `_record_skill_events` 吞异常：画像永不阻塞主流程
- P2 待做：i+1 排序权重（recommend 同档内弱维优先）、趋势时序、绝对等级标签决策
