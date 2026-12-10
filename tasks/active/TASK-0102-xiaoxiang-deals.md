# TASK-0102 小象超市省钱菜谱推荐工具

- **状态**：进行中
- **优先级**：中
- **项目**：tools/xiaoxiang-deals
- **创建日期**：2026-11-24
- **完成日期**：

## 原始需求

做个工具，采集小象超市中出清价/便宜（低于平常价格的百分之几）的商品，可以调整用餐人数，然后出推荐的菜谱和教程，附上成本（钱和时间），附上营养值，从营养学的角度给出推荐组。发布在 workbuddy，支持用手机访问。

用户对关键决策的选择：① 数据来源=账号实时抓取；② 发布形态→经两轮澄清后定为：常驻后端 + 本机抓取 + 内网穿透供手机访问（真·实时）。WorkBuddy 侧发静态入口页。

## 需求分析

- **目标**：抓小象打折食材 → 按人数出菜谱推荐（教程+钱/时间成本+营养+营养学推荐组）→ 手机实时可访问。
- **改动点**（引用项目地图 `docs/project_content.md`）：新增工具 `tools/xiaoxiang-deals/`；完成后更新工具索引行。
- **涉及数据**（引用数据地图 `docs/data_content.md`）：登录态 data/cache/；SQLite 历史价+快照 data/output/xiaoxiang-deals/；内置菜谱库+营养表 config/。

## 方案（已确认）

- **实现思路**：本机 Playwright 采集器（复用 xhs_crawler 登录态/风控即停模式）抓商品名/现价/划线价/分类 → 折扣率=(原价−现价)/原价 ≥ 阈值(默认20%可配)，无划线价用历史滚动均价 → 存 SQLite → FastAPI 后端（定时+手动刷新，托管前端）→ 手机自适应单页：人数步进器缩放份量/成本，内置菜谱库+营养表离线匹配，成本按整包购买+时间关键路径，推荐组=均衡0.5+便宜0.3+时间0.2 取Top3 → cloudflared/cpolar 内网穿透暴露公网 URL。
- **改动点清单**：
  - 新增 tools/xiaoxiang-deals/：crawler.py、db.py、server.py、config/recipes.json、config/nutrition.json、web/index.html、README.md、start.bat
  - 数据：data/cache/ 登录态、data/output/xiaoxiang-deals/ SQLite+快照（均不入 git）
  - 更新两张地图；WorkBuddy 静态入口页
- **风险与限制**：小象接口签名+行为风控、登录态易失效（首验重点）；穿透 URL 免费版会变；电脑需常开；合规限个人低频使用；营养值为估算。
- **用户确认日期**：2026-11-24

## 子任务

- [~] 子任务 1：连通性验证——**结论：Web 端不可用于抓取**。maicai.meituan.com 首页(200)仅为品牌落地页(4个二维码:APP/小程序/合作商/礼品卡)，无商品/价格/登录入口；/home /index /mall /store /waimai 全 404；无面向 PC 的 Web 商城。i.meituan.com 直接跳 verify.meituan.com 验证中心(风控)。按约定止损，回来与用户商量替代数据源。探测脚本 tools/xiaoxiang-deals/probe.py、probe_paths.py。
- [~] 子任务 1b：替代数据源验证——**结论：美团两条路都不通**（开放平台 API 只查自有门店商品+企业资质门槛+无全平台商品搜索 API；美团公开页 www.meituan.com 是企业官网、h5.waimai 需定位、i.meituan 跳验证中心，无免登录可见商品+现价+原价的官方页）。**已实测两个可用替代**：①山海惠购 shanyaohaicuo.cn（聚合美团到手价，现价+原价+降幅+历史最低，正是"低于平常价百分之几"，实测 200 可取，但第三方站）；②叮咚买菜海外站 dingdongfresh.com（生鲜商品名+现价+划线价，实测 200 可取，美元计价/海外）。用户追问 GitHub 有无现成工具。
- [x] 子任务 1e：**核实"山海惠购有无小象超市商品"——结论：没有**。实测 probe_shanyao.py / probe_shanyao2.py：山海惠购是美团**餐饮到店团购+外卖优惠券**聚合站（沪ICP备2024097392号-3，收录 749 件标准化品牌商品，来源全标"美团"，分类仅 外卖42/团购707），商品全是塔斯汀/麦当劳/CoCo/霸王茶姬/老乡鸡等餐饮套餐券，非生鲜。搜索"小象""买菜""蔬菜"均 0 件；搜"生鲜"23 件实为餐饮商家（袁记云饺等）菜品名带"生鲜"字样，非超市生鲜食材。**故山海惠购不满足"小象打折食材做菜谱"的核心诉求**，此前推荐需纠正。
- [~] 子任务 1c：GitHub 现成工具调研——**找到 Horizen5/xiaoxiang-capture**（小程序 CDP 抓包，★2，22天前活跃，MIT/工具 GPL）。用途与本项目几乎一致（README 写明"把菜价喂 AI 选菜/比价/配菜谱"）。能抓：商品名/现价(elementId 11)/规格/促销标签(elementId 12)/分类/SKU/图片。原理：CDP 连微信 PC 的小程序渲染进程钩 wx.request，只被动读响应、不重放不改参。硬约束：Frida 注入(杀毒报警、需重启微信复位)、Node18+、需人工开关小程序+翻页(或脚本2.1s/页自动补)。价格字段未见明确"原价/划线价"——折扣率需用本项目 SQLite 历史滚动价方案自行计算。sku-scout 实测小象接口被网关风控(403)，证实纯接口不可行、CDP旁路是唯一走通路。
- [~] 子任务 1d：本机环境实测（用户选"坚持真小象数据"后启动）——已确认：①本机 WMPF 内核=**26134**（微信客户端4.2.0.13，路径 …RadiumWMPF\26134\extracted\runtime），高于上游支持列表最新25715；②Node v22.22.2 ✓、Edge ✓、git ✓、**yarn 未装(用npm替代)**；③CDP 62000/看板8899 均未监听(未启动)。
  - 工具源码从 codeload.github.com 直连下载成功(git clone 因 Windows 证书吊销检查失败)，解压到 data/cache/xiaoxiang-capture-src/xiaoxiang-capture-main/。**start_beta.py 已默认带 `--auto-detect`**（第355行）。
  - 依赖：Python websockets ✓；npm 装了 frida17.27.5/protobufjs/ws/tsx，但 **frida 原生绑定 frida_binding.node 缺失**（prebuild-install 从 GitHub release 下载被本地代理 127.0.0.1:53470 证书问题阻断）。正确URL=github.com/frida/frida/releases/download/17.27.5/frida-v17.27.5-napi-v8-win32-x64.tar.gz (61MB)，正用多镜像+Python下载器补下(data/cache/dl_frida.py)。
  - 调研关键结论：①26134 **无成功先例**；Issue#317(今日)有人贴26134偏移配置称已验证但无日志；PR#311已加26134偏移未合并；Issue#312有26134用户报 `error in find wmpf version`。②**致命前置关卡**：src/platform/win32.ts 的 findWmpfProcess() 在 auto-detect 之前，若报 find wmpf version 错误则 auto-detect 无效。③注入需管理员权限、杀毒可能拦截、有封号风险(网友经验)。④无免注入替代法。
  - 已把 Issue#317 的26134偏移写入 frida/config/win32/addresses.26134.json（可跳过 auto-detect 扫描直接用）。**待 frida 二进制下完后实测注入能否连上 CDP 62000**。

- [ ] 子任务 2：采集器 + 登录态 + 折扣筛选 + SQLite 落库
- [ ] 子任务 3：FastAPI 后端（API + 定时/手动刷新 + 托管页面）
- [ ] 子任务 4：内置菜谱库 + 营养表 + 匹配映射
- [ ] 子任务 5：前端单页（人数/教程/成本/营养/推荐组）+ 手机自适应
- [ ] 子任务 6：内网穿透 + 手机真机验收
- [ ] 收尾：验收自查、经验沉淀、归档、更新地图、提醒 git

## 验收标准

> 三态：`[x]` 已真机验收 / `[~]` 开发完成或自测通过待真机 / `[ ]` 未完成。

- [ ] 采集库含商品名/现价/原价/折扣率/分类/抓取时间；折扣阈值可配
- [ ] 人数 1→N 份量与成本正确重算；菜谱命中打折食材可追溯；教程可执行
- [ ] 成本（元/分钟）与份量一致；营养标注估算口径；推荐组有可解释营养学排序
- [ ] 点「刷新」触发重新抓取并更新页面；手机经穿透 URL 打开自适应无横向滚动、闭环走通

## 变更记录

- 2026-11-24 创建；领号 102（next_id 已写回 103）。
