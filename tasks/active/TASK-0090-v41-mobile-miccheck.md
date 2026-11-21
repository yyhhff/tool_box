# TASK-0090 french-learner v4.1 口袋里的呀呀 + Mic Check（响应式 + PWA + 启动收敛 + 麦克风自检）

- **状态**：已合并 main（集成完成 2026-11-21 晚：对齐仅并校准 1 提交零冲突，506 回归绿 + 装配冒烟；**待用户真机验收**：手机同 WiFi 学习闭环 + PWA 安装 + Mic Check 四步流，通过后点亮 ROADMAP_DEFS + 归档 + 清理 worktree）
- **优先级**：高
- **项目**：french-learner
- **创建日期**：2026-11-21
- **完成日期**：

## 原始需求

MASTER_PLAN §5 v4.1 详案 + 用户拍板 Mic Check 并入（方案 A）+ 用户授权升级"分支即授权、token 最大化、立即开工"。

## 需求分析（MASTER_PLAN §5 + mic-check-proposal.md）

- **目标**：①响应式布局（手机/窄屏可用，tab 栏折叠为底部导航）②PWA manifest+SW（零构建，SW 注册带 isSecureContext 判断，局域网诚实降级）③启动收敛（双 cmd 窗口→单窗口 + stop.bat 一键停）④语音服务按需拉起（lazy start + 空闲 10 分钟退出）⑤Mic Check 四步流（电平条/简单句跟读/复听对比/ASR 反馈，三态判定）
- **改动点**：worktree v4.1-mobile 分轮实施（A1 响应式 → C1+D2 启动收敛 → B1 PWA → E Mic Check）
- **涉及数据**：无新数据表；PWA 资产（manifest.json/sw.js）入 git

## 方案（已确认，对比选定）

- **实现思路**（夜间章程代行确认，用户"立即开工"指示 + 方案对比已呈用户无异议）：A1 媒体查询追加段（非移动优先重构）/ B1 manifest+SW 诚实降级（自签 https 与反代否决——SW 只在 secure context 生效的约束）/ C1 双窗口收敛（双 venv 依赖隔离否决合并方案）/ D2 lazy 拉起（常驻否决，首次请求 loading 提示在 Mic Check 交互里）/ E 独立 miccheck.js view
- **改动点清单**：frontend（styles.css .m- 段 + views/miccheck.js + manifest.json + sw.js + index.html 挂载）、start.bat/stop.bat、backend/routers/asr.py（lazy spawn 逻辑）——分轮落地
- **风险与限制**：SW 只在 secure context 生效（局域网 http 诚实降级，iOS 添加主屏仍可用）；lazy ASR 首次请求等几十秒（Mic Check loading 提示覆盖）
- **用户确认日期**：2026-11-21（用户拍板 A + 立即开工；方案对比已呈，无异议）

## 子任务

- [x] 轮 1：A1 响应式（d75aabc：≤768px 底部导航 5 高频+更多抽屉 5 入口、单列化、触控≥44px、10 tab 可达性全核对）
- [x] 轮 2：C1+D2（479cd2e：start.bat 收敛 YAYA_ASR_ALWAYS 兼容开关 + stop.bat 一键停 GBK/CRLF + lazy ASR spawn/轮询45s/空闲10min退出，37 例）
- [x] 轮 3：B1 PWA（d7db09a：manifest + 零构建 SW 三策略 + 品牌 SVG/PIL PNG 图标 + isSecureContext 诚实降级；实启后端验证 /sw.js /manifest.json 可达）
- [x] 轮 4：E Mic Check（ae0391e：miccheck.js 445 行四步流 + 三态判定 + lazy loading 态 + 资源释放 MutationObserver + 11 tab 可达性全通 + 浏览器冒烟过）
- [x] 轮 5：车道收尾（对齐 merge 零冲突 + 506 回归绿 + 装配冒烟 + 置待集成→已合并待真机验收）

## 验收标准（MASTER_PLAN §5 草案 + Mic Check 提案 §6）

- [ ] 手机浏览器（同 WiFi）完成一次完整学习闭环（复习+阅读+对话）
- [ ] PWA 可安装（localhost）；局域网 http 降级说明诚实展示
- [ ] Mic Check 四步流全过（电平条起伏/复听自己/复听标准音/转写正确/三态判定）
- [ ] 无麦克风/拒绝权限 → ❌ 提示不卡死
- [ ] stop.bat 一键停全服务；ASR lazy 拉起（首请求等待有 loading）
- [ ] 全量测试回归全绿

## 变更记录

- 2026-11-21 创建（领号 next_id 90→91；计数器校准通过：看板最大 0089、计数器 90 一致；看板活动行写入工作区不提交——并行会话活跃避免卷入其进行中登记行）
- 排产说明：ARR-POL（二期政策接入）让路——并行会话已立项 ARR MASTER_PLAN（v1.0→v4.0，今日用户确认），其版本表无政策条目，README 二期与该路线的归属需用户裁定；workbuddy 维持让路
- 2026-11-21 集成完成：worktree 对齐 merge（仅并校准 1 提交零冲突）→ 506 回归绿 → 主工作区合并落地 → 装配冒烟（speaking/asr 路由共存，数据全加载）→ MASTER_PLAN 置"已合并 main 待真机验收"（french-learner e38e0de）
- 授权升级实战数据：本任务 4 轮派发消耗约 1524+633+83.9+728.9 万 tokens（合计约 2970 万，token 最大化模式首轮验证）