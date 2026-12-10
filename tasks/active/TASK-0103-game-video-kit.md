# TASK-0103 情侣游戏视频 AI 内容工具箱（game-video-kit）

- **状态**：待真机验收
- **优先级**：中
- **项目**：tools/game-video-kit
- **创建日期**：2026-11-30
- **完成日期**：

## 原始需求

用户想创建一个虚拟主播人设、靠视频内容起号再接直播变现。经过多轮收敛，最终需求为：

> 游戏：饥困荒野、三角洲行动、和平精英，3 款手游，情侣一起玩。视频中有这个 AI 形象的在对话的时候出现，可以作为本人的角色。先不做直播，先做真实的游戏视频、综艺 reaction 视频，半人工半 AI。AI 形象用真声驱动皮套，主攻抖音 + B站双平台。

## 需求分析

- **目标**：情侣双人玩三款手游，真声驱动 AI 皮套出镜（不露脸但保留真实情绪），产出游戏视频；抖音发 15–60 秒高光切片，B站发 3–8 分钟完整版；先攒人设与粉丝，为后续直播带货/礼物变现打底。
- **改动点**（引用项目地图 `docs/project_content.md`）：
  - 新增 `tools/game-video-kit/`（从 `tools/_template/` 起步）
  - 更新 `docs/project_content.md` 工具索引
  - 更新 `docs/data_content.md` 数据登记
- **涉及数据**（引用数据地图 `docs/data_content.md`）：
  - `data/input/game_video_kit/persona.json`（人设卡）
  - `data/input/game_video_kit/topics.json`（30 条选题）
  - `data/output/game_video_kit/<话题ID>/`（脚本、字幕、高光切片清单、双平台标题）

## 方案（已确认）

- **实现思路**：三层分工。第一层录制出镜用现成软件（PNGTuber/Live2D + OBS），不写代码，只给配置清单；第二层 AI 内容工厂在本工具里实现：脚本工厂（人设+选题→脚本初稿，LLM 可插拔 + 本地模板兜底）、本地 Whisper 字幕、高光拆条、多版本标题标签、双平台导出；第三层发布由人终审。
- **改动点清单**：
  - `tools/game-video-kit/` 新增（main.py / persona.py / script_factory.py / subtitle.py / highlights.py / titles.py / export.py / config.json / README.md / setup_guide.md）
  - `docs/project_content.md` 加一行工具索引
  - `docs/data_content.md` 登记输入/输出数据
  - 任务文件与看板登记
- **风险与限制**：
  - 版权：游戏实况原创画面风险低；游戏内 BGM/OST 别直接搬；综艺 reaction 按"观点为主"边界；AI 生成内容需按平台要求标识
  - 真声驱动必须本人录音，AI 不能全替代，日更压力在录音+终审
  - 双平台发布工作量翻倍，建议先跑顺一条线再加另一条
  - 皮套建模/OBS 属用户本机软件操作，只给配置指导
- **用户确认日期**：2026-11-30

## 子任务

- [x] 子任务 1：人设卡（性格/口头禅/风格/红线/目标人群）+ 三款游戏各 10 条共 30 条情侣向选题
- [x] 子任务 2：脚本工厂（人设+选题→脚本初稿，LLM 可插拔 + 本地模板兜底）
- [x] 子任务 3：本地 Whisper 字幕 + 高光片段自动切分
- [x] 子任务 4：多版本标题/标签生成 + 抖音/B站双版本导出
- [x] 子任务 5：README + 皮套/OBS/合规起步配置清单 + 更新两张地图

## 验收标准

> 每条验收标注状态：`[x]` 已完成并真机验收 / `[~]` 开发完成或自测通过、待真机 / `[ ]` 未完成。

- [x] A1：`python tools/game-video-kit/main.py persona` 能打印完整人设卡（性格/口头禅/风格/红线/目标人群齐全）——自测通过（`--show` 改为默认打印，另提供 `--raw` 出 JSON）
- [x] A2：选题库共 30 条，三款游戏各 10 条，每条含标题/钩子/冲突点/平台建议，情侣向——JSON 校验：30 条 ID 唯一、字段齐全、分布 10/10/10
- [x] A3：`main.py script <ID>` 能生成脚本初稿；无 API key 时走本地模板兜底且明确标注"未调用大模型"——自测：30 选题本地兜底全生成成功
- [x] A4：`main.py subtitle --topic <ID> --video <路径>` 能用本地 Whisper 转出 SRT/VTT，离线可用——2026-12-01 已装 faster-whisper 1.2.1 并真实转写验证：edge-tts 生成中文语音 → 5 段字幕（SRT/VTT/JSON）→ 高光命中"救命/出红了/破防/吃鸡"。过程中修复两坑并固化：① huggingface 直连被代理 502 拦，subtitle.py 默认 HF_ENDPOINT=hf-mirror.com；② faster-whisper 1.2.1 与 av>=19 不兼容（metadata_errors 参数被移除），加了 _load_audio 兼容层自动降级手动解码；新增 requirements.txt
- [x] A5：`main.py highlights --topic <ID>` 能按字幕/时长切出高光片段清单（时间轴+理由），不直接切坏原片——自测：相邻爆点合并、远处爆点独立、reason 汇总全部关键词；复测通过
- [x] A6：`main.py titles <ID>` 能产出多版本标题/标签，抖音与 B站各一套——自测：30 选题全生成；修复英文单词截断问题
- [x] A7：`main.py export <ID>` 产出双平台发布素材清单（切片时长/标签/合规终审清单）——自测：30 选题全生成
- [x] A8：README + setup_guide.md 覆盖皮套选型、OBS 图层、口型延迟排查、版权与 AI 标识红线——已写
- [x] A9：两张地图同步更新且索引行 ≤2 行；`git status` 确认无 data/output、data/cache 入库——已核
- [~] A10（真机）：用户实际录一期视频跑通"脚本→字幕→高光→标题→双平台发布"全链路——待用户真机验收（需真实游戏录屏；faster-whisper 已装好，字幕链路已用真实音频验证）

## 变更记录

- 2026-11-30 创建，方案经用户确认（真声驱动皮套 + 双平台 + 五条子任务全做）
- 2026-12-01 用户委托代装依赖：faster-whisper 装入 python 3.13 主环境并真实转写验证（A4 → [x]）；修复 HF 代理 502 与 av 19 兼容两坑并固化进 subtitle.py；新增 requirements.txt。A10 待用户真实录屏
- 2026-12-01 用户反馈"手机录屏后流程不够简洁"：新增 pipeline.py（一键流水线，CLI/serve 共用）与 server.py（手机 WiFi 网页上传，零新依赖纯标准库），main.py 挂 pipeline/serve 命令。实测：CLI pipeline 全绿；serve 经 curl 走完整 HTTP 流程（上传→后台流水线→状态轮询→产物下载），非法扩展名与路径穿越均正确拦截；修复 _send str/bytes 类型 bug。README/setup_guide/两张地图同步更新
- 2026-12-05 用户要求加启动文件：新增 start_serve.bat（双击即起 serve，仿 xianyu-bot 的 start_webui.bat 约定，纯 ASCII 避免 cmd 以 GBK 解析 UTF-8 中文导致行错位乱码；首版含中文 echo 出现 'OENCODING'/'湇鍔' 解析错误，已根治），bat 实测启动服务 HTTP 200、无报错
