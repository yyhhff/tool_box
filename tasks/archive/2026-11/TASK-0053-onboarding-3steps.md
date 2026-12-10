# TASK-0053 首次引导 onboarding（≤3 步可跳过）

- **状态**：已完成
- **优先级**：高
- **项目**：tools/french-learner
- **创建日期**：2026-11-20
- **完成日期**：2026-11-20

## 方案（UX_PROGRESS_PLAN 方案 F）

三步浮层，每步可跳过，零强制词（全程"可以/随时/都行"口径）：
1. **🌱 欢迎**："你好呀，我是呀呀"——无红叉、说错没关系的安抚 + 「开始慢慢学」/「先随便逛逛」
2. **🎯 定级引导**："12 道小题…也可以先去对话和阅读里逛逛，随时回来测都行" + 「去测一测」（直接 switchView('assessment')）/「先不了」
3. **🧭 三入口点拨**：💬 对话陪练 / 📖 分级阅读 / 🌱 我的成长 一行三卡 + 「好，开始吧」

右上角常驻「先随便逛逛」跳过链接；点背景关闭同样算跳过。

## 关键决策

- **一次性标志**：localStorage `yaya_onboarding_seen`，仅存 UI 展示标记不存学习进度（与 pron_tip_shown 同口径）
- **跳过也算看过**：真机验收中发现跳过路径若不写 seen，每次刷新都会再弹，违反方案"只出现一次"——修正为任何关闭路径统一标记
- 老用户（已有 localStorage 的浏览器）也会看到一次引导——可接受，因其内容对新老用户都是温和的入口说明；如需按 profile_initialized 区分，P1 再加

## 改动点

- `frontend/index.html`：obOverlay 浮层（复用 .overlay 遮罩）+ js v32
- `frontend/styles.css`：ob-box/ob-entry/ob-dots 等（复用设计变量与 pop 动画）；ob-entry flex 收缩保证三卡一行
- `frontend/app.js`：ONBOARDING_KEY + maybeShowOnboarding/showOnboardingStep/closeOnboarding/goOnboardingTarget；init() 末尾挂载

## 验收（真机全过）

- [x] 首次访问：浮层出现，step1 内容与跳过链接正确（fix-ob1.png）
- [x] 步进：step1→2（去测一测 → 直接切定级视图并关闭+写 seen）；step2"先不了"→step3 三入口
- [x] seen 后刷新不再出现（同会话 reload 验证）
- [x] 跳过/背景关闭后不再出现（修正后）
- [x] 三卡一行并排、圆点进度、样式与设计语言一致（fix-ob2/ob3.png）
- [x] `node --check` 通过；定级页/对话页零回归
