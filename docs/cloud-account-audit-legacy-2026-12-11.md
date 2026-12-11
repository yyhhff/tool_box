# 另一账号（老应用）云资源盘点报告（2026-12-11，只读）

> 触发：用户切换账号后要求盘点另一边资源。
> 对象：`wbapp_Axofthq5Vhewj6RD0IncyL`（老应用，此前发布账号侧无权读取）。
> 性质：全程只读，未改动任何云端对象。

## 一、账号归属确认

| 应用 ID | 当前账号（切号后）可读性 | 说明 |
|---------|------------------------|------|
| `wbapp_Axofthq5Vhewj6RD0IncyL` | ✅ 可读（26 表） | 本账号应用 = 老应用 |
| `wbapp_EJ9n73H0NPfXIMXefG2J9F` | ❌ `does not belong to caller` | 发布账号，现已不可读 |

工具归属校验双向验证通过，账号切换生效。

## 二、老应用云资源清单

### 数据表（26 张，含行数）

| 表 | 行数 | 表 | 行数 |
|----|------|----|------|
| input_texts | **106** | dialogue_turns | 9 |
| input_lines | **536** | scenes | 4 |
| input_words | **686** | vn_runs | 3 |
| invited_emails | 2 | vn_trace | 2 |
| users | 1 | 其余 15 张 | 0 |

**其余 15 张空表**：achievements / attempts / auth_tokens / families / feedback / grammar_error_log / listening_logs / pron_score_logs / pronunciation_progress / reading_logs / review_logs / sessions / skill_events / skill_profile / speaking_reports / word_cards / xp_events（含部分未列全的空表，以 26 张总数为准）。

### 函数（23 个）

- 阅读/输入类 4 个：`collect_input_words` / `complete_reading` / `log_grammar_error` / `upsert_pron_progress`
- 邀请闸门：`is_invited`
- VN 系列 18 个：`vn_start` / `vn_step_atomic` / `vn_settlement` / `vn_frozen_*` / `vn_semantic_*`（部分）等

**版本差异（关键）**：老应用的 `vn_step_atomic` 与 `vn_settlement` **缺少 P7 语义判定参数**（`p_semantic_verdict` / `p_semantic_delta` / `p_semantic_char`），是升级前的旧版本。发布账号侧为新版 32 函数（含语义判定 + 5 个语义辅助函数）。

### 邀请名单（2 个邮箱）

- `2273508857@qq.com`、`iayuhg@qq.com`
- 发布账号侧有 3 个（多 `iayuhg@gmail.com`）

## 三、关键发现与价值判断

1. **全量语料在老账号**：`input_texts/input_lines/input_words = 106/536/686`，与本地 `deploy_workbuddy/data/input/texts.json`（106 篇）完全一致。发布账号目前只有 8/48/60 样本。
   - 意义：发布账号若要补齐全量语料，**数据源现成**（本地 texts.json + 老账号云端均可用）。但注意两边账号隔离，不能直接跨账号同步，需从本地 texts.json 用 `parameters` 直传结构化数组灌入发布账号（复用 TASK-0140 已验证手法）。
   - 上次"全量语料灌不完"卡在传输瓶颈，正解已找到（结构化数组），现在补齐 WHENEVER 都是机械劳动。

2. **老账号函数是旧版**：缺 P7 语义参数。说明发布账号的 VN 函数是在老账号基础上二次开发升级的，老账号是历史快照。

3. **两边数据结构同源**：`dialogue_turns` / `families` / `invited_emails` / VN 函数签名几乎一致，印证了 `invited_emails.note="from legacy cloud app"` 记录的历史迁移——发布账号从老账号派生，后续独立演进。

4. **老账号无独有价值数据需抢救**：除全量语料（本地已有一份）外，users=1 / dialogue_turns=9 / vn_runs=3 均为测试残留，无业务价值。

## 四、结论与建议

- **生产环境无需依赖老账号**：发布账号侧完整健康，线上服务正常。
- **唯一值得迁移的资产：全量 106 篇语料**（如需让线上阅读/词库内容更丰富）。数据源本地已有，可从本地灌入发布账号，不涉及跨账号读取。
- **老账号整体可弃用**：函数旧版、数据为测试残留，用户此前已确认老应用待删除。
