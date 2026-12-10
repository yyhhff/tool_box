# game-video-kit — 情侣游戏视频 AI 内容工具箱

## 用途

给"情侣双人玩手游 + 真声驱动 AI 皮套出镜"的视频创作者提供内容流水线：脚本初稿、本地字幕、高光切片清单、多平台标题标签、双平台发布清单。三款目标游戏：饥困荒野、三角洲行动、和平精英（选题库可扩展）。

**它不做**：皮套建模、OBS 推流、自动发布。这些由人完成，见 `setup_guide.md`。

## 三层架构

| 层 | 内容 | 谁做 |
|----|------|------|
| 1 录制出镜 | 真声 + AI 皮套（PNGTuber/Live2D）+ OBS 合成 | 人 + 现成软件 |
| 2 内容工厂 | 脚本 / 字幕 / 高光 / 标题 / 发布清单 | 本工具 |
| 3 发布 | 抖音切片 + B站长版，人工终审 | 人 |

## 安装

```bash
# 可选 1：本地字幕（不用则跳过，其余命令零依赖）
python -m pip install -r tools/game-video-kit/requirements.txt

# 可选 2：LLM 脚本/标题（不配则自动走本地模板兜底，产物明确标注）
# 用环境变量或直接改 config.json：
#   GAME_VIDEO_LLM_URL=https://api-inference.modelscope.cn/v1
#   GAME_VIDEO_LLM_MODEL=Qwen/Qwen3-32B
#   MODELSCOPE_ACCESS_TOKEN=<你的 token>   # 免费额度，ModelScope 创空间可用
```

零依赖也能跑：`persona` / `topics` / `script --no-llm` / `titles`（本地兜底）/ `highlights`（喂字幕 JSON）。

## 手机工作流（最简路径，推荐）

手机玩游戏 + 手机录屏，然后一条命令都不用敲——**双击 `tools/game-video-kit/start_serve.bat`** 即可（或命令行 `python tools/game-video-kit/main.py serve`）。

手机连同一 WiFi，浏览器打开打印出的地址（如 http://192.168.x.x:8310），
网页上选选题 + 选录屏视频 → 上传 → 电脑自动跑完整流水线，页面直接显示
高光切片、双平台标题和产物文件（可点击查看）。上传的视频存
`data/input/game_video_kit/uploads/`。Windows 首次启动弹防火墙时选"允许"。

## 用法（命令行，逐条可控）

```bash
cd D:/code/tool_box

# 1. 看人设 / 选题
python tools/game-video-kit/main.py persona
python tools/game-video-kit/main.py topics --game 三角洲行动

# 2. 生成脚本初稿（无 key 自动降级为本地模板，产物会标注）
python tools/game-video-kit/main.py script J-01
python tools/game-video-kit/main.py script J-01 --no-llm --duration 45

# 3. 一键流水线：视频 → 字幕 → 高光 → 标题 → 发布清单
python tools/game-video-kit/main.py pipeline --topic J-01 --video path/to/recording.mp4

# 4. 分步执行（与 pipeline 等价，逐条可控）
python tools/game-video-kit/main.py subtitle --topic J-01 --video path/to/recording.mp4
python tools/game-video-kit/main.py highlights --topic J-01 --top 5
python tools/game-video-kit/main.py titles J-01
python tools/game-video-kit/main.py export J-01
```

## 输入 / 输出

| 类型 | 路径 | 说明 |
|------|------|------|
| 输入 | `data/input/game_video_kit/persona.json` | 人设卡（性格/口头禅/红线/互动规则） |
| 输入 | `data/input/game_video_kit/topics.json` | 30 条选题，三款游戏各 10 条 |
| 配置 | `tools/game-video-kit/config.json` | LLM 端点、Whisper 模型、高光关键词 |
| 输出 | `data/output/game_video_kit/<选题ID>/` | 脚本、字幕、高光清单、标题、发布清单（不入 git） |

## 诚实边界

- 无 LLM key 时脚本/标题走本地模板，产物明确写"未调用大模型"——不假装 AI 生成。
- `highlights` 只给建议区间，不直接切原片：保留人工终审，避免切坏素材。
- 字幕依赖 `faster-whisper` 本地运行；没装时给明确安装提示，不静默失败。
- 真声驱动意味着你必须本人录音，AI 只做初稿和后期，不替你说话。

## 合规提醒

- AI 生成/合成内容按平台要求标识，不冒充真人。
- 游戏实况原创画面可用，但别直接搬游戏 OST/BGM 或综艺原片做实质替代。
- 拌嘴限于游戏事件，收尾回到并肩作战，不制造现实情侣对立。

详细起步配置见 `setup_guide.md`。
