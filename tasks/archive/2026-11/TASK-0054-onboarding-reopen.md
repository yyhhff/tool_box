# TASK-0054 手动重温引导入口

- 日期：2026-11-20
- 状态：已完成归档

## 需求
首次引导关闭后（seen 标志写入）没有任何入口可以再看一遍。用户希望可以手动重新开启。

## 改动
- `frontend/app.js`：新增 `reopenOnboarding()` —— 直接 `showOnboardingStep(1)` 从头重走；关闭路径复用 `closeOnboarding`，会照常写 seen 标志，与"自动弹出只出现一次"逻辑互不影响
- `frontend/index.html`：全局页脚标语右侧加 `<button class="ob-again">🌱 重温引导</button>`（帮助类全局操作放页脚是标准位置）
- `frontend/styles.css`：`.ob-again` 低调小链接（11px muted、opacity .75、hover 显青绿）；css v29 / js v33

## 验收（agent-browser 真机，单命令 open+eval）
1. 新会话首访自动弹出 ✓；手动点页脚按钮也能打开第 1 步 ✓
2. seen=1 后刷新不自动弹 ✓，页脚按钮仍在 ✓
3. 手动重温打开 → 三步可正常走（step2 内容/圆点正确）✓，seen 标志保留 ✓
4. 截图 `docs/design/fix-ob-again.png`：页脚入口低调协调

## 备注
- 设计取舍：不放顶栏（太抢眼）、不放成长页（入口埋太深），页脚符合"帮助/引导类全局操作"惯例
