# -*- coding: utf-8 -*-
"""h1_2026 分析台自检启动脚本。

自检项：HTML 结构闭合、JS 语法(node --check)、内嵌 SNAPSHOT 六表完整性、
P2-2 图表函数、v1.1 引导层、v1.2 视图化、CRLF 行尾、CSV(BOM/行数) 与 JSON 快照一致性。
全部通过后自动用默认浏览器打开页面；任一失败则退出码 1，不打开。

用法:
    python selfcheck.py              # 自检 + 通过后打开页面
    python selfcheck.py --check-only # 仅自检, 不打开(适合 CI/定时巡检)
"""
import json
import re
import subprocess
import sys
import webbrowser
from pathlib import Path

BASE = Path(__file__).resolve().parent
HTML = BASE / "h1_2026.html"
OUT = BASE.parent.parent / "data" / "output" / "h1_2026"
CSV = OUT / "h1_2026_market.csv"
JSONF = OUT / "SNAPSHOT_DATA.json"

fails = []

def check(name, cond, detail=""):
    ok = bool(cond)
    if not ok:
        fails.append(name)
    print(("PASS  " if ok else "FAIL  ") + name + (("  :: " + str(detail)) if (detail and not ok) else ""))

# 1. 文件存在
check("HTML 文件存在", HTML.exists(), HTML)

text = HTML.read_text(encoding="utf-8") if HTML.exists() else ""

# 2. 结构闭合（各恰好 1 个 + 尾部 init();）
for tag in ("<script>", "</script>", "</body>", "</html>"):
    check("结构 %s 恰好 1 个" % tag, text.count(tag) == 1, "count=%d" % text.count(tag))
check("尾部 init(); 收口", re.search(r"init\(\);\s*</script>", text) is not None)

# 3. JS 语法（提取 <script> 段交给 node --check）
script = re.search(r"<script>\r?\n(.*)\r?\n</script>", text, re.S)
if script:
    tmp = BASE / ".selfcheck_tmp.js"
    tmp.write_text(script.group(1), encoding="utf-8", newline="")
    r = subprocess.run(["node", "--check", str(tmp)], capture_output=True, text=True)
    check("JS 语法 node --check", r.returncode == 0, (r.stderr or "").strip()[:200])
    tmp.unlink(missing_ok=True)
else:
    check("提取 <script> 段", False)

# 4. 内嵌 SNAPSHOT 六表
try:
    i = text.index("var SNAPSHOT = ")
    line = text[i:text.index("\n", i)]
    snap = json.loads(line[len("var SNAPSHOT = "):].rstrip().rstrip(";"))
    keys = ["market", "chain", "growth", "compare", "watch", "macro"]
    check("SNAPSHOT 六键齐全", all(k in snap for k in keys),
          "missing=" + str([k for k in keys if k not in snap]))
    check("SNAPSHOT 六表均非空", all(isinstance(snap.get(k), list) and snap[k] for k in keys),
          str({k: len(snap.get(k, [])) for k in keys}))
    codes = [str(r.get("code")) for r in snap.get("market", [])]
    check("market code 无重复", len(codes) == len(set(codes)),
          "total=%d uniq=%d" % (len(codes), len(set(codes))))
except (ValueError, json.JSONDecodeError) as e:
    snap = {}
    check("解析内嵌 SNAPSHOT", False, e)

# 5. P2-2 图表函数
for fn in ("svgDivergingBars", "renderLinkProfitChart", "renderIndexYTDChart",
           "techMiniSvg", "mountChart", "injectMicroCharts"):
    check("图表函数 %s 存在" % fn, ("function %s(" % fn) in text)

# 5.1 v1.1 零基础引导层（TASK-0086）
for token in ('id="onboarding"', 'id="roadmap-card"', 'id="ob-quiz"',
              'id="ob-starter-grid"', 'class="rm-node done"', 'class="rm-node doing"',
              'var OB_KEY', 'function obInit()', 'body.beginner-mode'):
    check("v1.1 引导层含 %s" % token, token in text)
check("v1.1 定级 5 题齐全", all(('name="q%d"' % i) in text for i in range(1, 6)))
check("v1.1 localStorage 读写键一致",
      "localStorage.getItem(OB_KEY)" in text and "localStorage.setItem(OB_KEY" in text)
check("v1.1 引导层只读 SNAPSHOT 不改数据",
      "SNAPSHOT.market.slice()" in text and "obRenderStarter" in text)
check("v1.1 init 调用 obInit", re.search(r"obInit\(\);[\s\S]{0,120}viewInit\(\);", text) is not None)
check("v1.1 精选视图不新增外部依赖",
      "<script src" not in text and "cdn." not in text)

# 5.2 v1.2 视图化（TASK-0088）
for token in ('id="viewbar"', 'id="view-mode-tab"', 'id="view-mode-pano"',
              'id="view-kpi-toggle"', 'id="globalbar"', 'id="filter-toggle"',
              'var VIEW_KEY', 'var VIEW_SECTION_ID', 'function viewInit()',
              'function viewSelect(', 'body.tab-mode', 'body.kpi-expanded',
              '.globalbar.folded .row', 'class="kpi-item kpi-extra"',
              'viewSelect(a.getAttribute(\'data-section\'), e)'):
    check("v1.2 视图化含 %s" % token, token in text)
check("v1.2 KPI 折叠 4 张", text.count('class="kpi-item kpi-extra"') == 4,
      "count=%d" % text.count('class="kpi-item kpi-extra"'))
check("v1.2 六板块 Tab 映射齐全",
      all(("%s:'s%d'" % (k, i)) in text for i, k in
          enumerate(("market", "chain", "growth", "compare", "watch", "macro"), 1)))
check("v1.2 localStorage 读写键一致",
      "localStorage.getItem(VIEW_KEY)" in text and "localStorage.setItem(VIEW_KEY" in text)
check("v1.2 init 调用 viewInit", re.search(r"viewInit\(\);[\s\S]{0,120}drawerInit\(\);", text) is not None)
check("v1.2 beginner-mode 压过 tab-on", "display:none !important" in text)

# 5.3 v1.3 公司详情侧滑抽屉（TASK-0089）
for token in ('id="drawer-mask"', 'id="company-drawer"', 'id="dw-close"', 'id="dw-body"',
              'var DW_SECTIONS', 'function drawerOpen(', 'function drawerClose()',
              'function drawerInit()', 'data-dw-code', 'function dwVal(',
              'boolTrue(r.enteredOfficial)'):
    check("v1.3 抽屉含 %s" % token, token in text)
check("v1.3 抽屉覆盖四个公司板块",
      all(("%s:'" % k) in text for k in ("market", "growth", "compare", "watch")))
check("v1.3 抽屉只读 DATA 无写操作",
      "dwFind(code, prefer)" in text and "DATA[order[j]]||[]" in text)
check("v1.3 同代码跨板块优先当前板块",
      "if(prefer && has(DW_SECTIONS,prefer)) order.push(prefer)" in text)
check("v1.3 缺失字段显示待填", "return '<span style=\"color:#8894a6;\">待填</span>'" in text)
check("v1.3 三路径关闭（按钮/遮罩/Esc）",
      "$('dw-close').addEventListener('click',drawerClose)" in text and
      "$('drawer-mask').addEventListener('click',drawerClose)" in text and
      "e.key==='Escape'" in text)
check("v1.3 init 调用 drawerInit", re.search(r"drawerInit\(\);[\s\S]{0,160}ConceptSystem\.init\(\);", text) is not None)
check("v1.3 抽屉不新增外部依赖", "<script src" not in text and "cdn." not in text)

# 5.4 v2.0 财报语言：概念卡 + SM-2（TASK-0091）
for token in ('id="concept-panel"', 'id="concept-grid"', 'id="cp-due-badge"',
              'var CONCEPTS', 'var ConceptSystem', 'function schedule(rating,state)',
              'arr_concept_srs', 'function isDue(st)',
              'ease=Math.max(1.3', 'data-rate="1"', 'data-rate="4"'):
    check("v2.0 概念卡含 %s" % token, token in text)
check("v2.0 概念卡 ≥20 张",
      text.count("{id:'") >= 20, "count=%d" % text.count("{id:'"))
check("v2.0 每卡含定义/举例/小测", all(t in text for t in ('cc-def','cc-ex','cc-quiz','.fb')))
check("v2.0 SM-2 移植 srs.py 四档评分",
      "interval=reps===1?1:(reps===2?6:Math.round(prev*ease))" in text and
      "reps=0; interval=1;" in text)
check("v2.0 i+1 接 v1.1 定级档位", "arr_beginner_profile" in text and "level().indexOf('零')" in text)
check("v2.0 init 调用 ConceptSystem.init",
      re.search(r"ConceptSystem\.init\(\);[\s\S]{0,120}IndustryMap\.init\(\);", text) is not None)
# 5.5 v2.2 看懂一个行业：行业地图（TASK-0092）
for token in ('id="industry-map"', 'id="im-flow"', 'id="im-checklist"',
              'id="im-chain-tabs"', 'id="im-export-btn"', 'var IndustryMap',
              'var MAPS=', 'function exportOnePager()', 'arr_industry_checklist'):
    check("v2.2 行业地图含 %s" % token, token in text)
check("v2.2 三条产业链上中下游", all(k in text for k in ("'AI算力':{", "'新能源汽车':{", "'光伏':{")))
check("v2.2 环节数据取自 SNAPSHOT.chain", "chainRows(name)" in text and "DATA.chain.filter" in text)
check("v2.2 导出为教学示意非投资建议", "教学示意，非投资建议" in text and "new Blob(" in text)
check("v2.2 init 调用 IndustryMap.init", re.search(r"IndustryMap\.init\(\);[\s\S]{0,80}init\(\);", text) is not None)

# 5.2 v2.1 故事化带读 + 规则式可追问（TASK-0093）
for token in ('var CompanyStory=(function(){', 'function storyHtml(', 'function answer(',
              'function miss(', 'data-cs-q=', 'id="cs-answer"', 'cs-chip',
              'var INTENTS=[', "keys:['毛利率'", "keys:['roe'", "keys:['净利率'",
              "keys:['护城河'", "keys:['商誉'", 'CompanyStory.mount(r,sec,code)',
              'CompanyStory.init();', 'cs-disclaimer'):
    check("v2.1 故事化问答含 %s" % token, token in text)
check("v2.1 意图表 ≥10 类", text.count("keys:[") >= 10 or text.count("keys: [") >= 10)
check("v2.1 诚实降级不编造", "按不编造原则不填数字" in text and "不想编个答案误导你" in text)
check("v2.1 原文入口三路径", all(k in text for k in ("data-cs-act=\"concept\"", "data-cs-act=\"data\"", "data-cs-act=\"pdf\"")))
check("v2.1 故事段只读 SNAPSHOT 字段", "byCode(code)||r" in text and "chainRow(r)" in text)
check("v2.1 无买卖判断措辞", all(k not in text for k in ("买入", "卖出", "目标价", "建议持仓")))
check("v2.1 init 调用 CompanyStory.init", re.search(r"CompanyStory\.init\(\);[\s\S]{0,20}init\(\);", text) is not None)
check("v2.1 不新增外部依赖", "<script src" not in text and "cdn." not in text)

# 5.6 v3.0 每天十分钟：今日任务 + XP/连续天数/成就 + 六维成长雷达（TASK-0098）
for token in ('id="daily-card"', 'id="dc-tasks"', 'id="dc-streak"', 'id="dc-radar"',
              'id="dc-notes"', 'id="dc-badges"', 'var DailySystem=(function(){',
              "var KEY='arr_daily_state'", 'function mark(', 'function bump(',
              'function roll(', 'function radarValues()', 'function radarSvg(',
              "var DIMS=['读表','概念','行业','风险识别','表达','估值常识']"):
    check("v3.0 学习闭环含 %s" % token, token in text)
check("v3.0 今日三任务齐全", all(("id:'%s'" % k) in text for k in ("read", "review", "ask")))
check("v3.0 localStorage 读写键一致",
      "localStorage.getItem(KEY)" in text and "localStorage.setItem(KEY,JSON.stringify(s))" in text)
check("v3.0 断签只重置连续天数不清 XP",
      "if(s.date && dayDiff(s.date,t)>1) s.streak=0;" in text and "XP 与成就永不清零" in text)
check("v3.0 四处行为埋点齐全",
      all(k in text for k in ("DailySystem.mark('read')", "DailySystem.mark('review')",
                              "DailySystem.mark('ask')", "DailySystem.bump('industry'")))
check("v3.0 风险识别埋点只读命中意图", "if(res.risk) DailySystem.bump('risk')" in text and
      "var risk={ocf:1,dar:1,deduct:1,caliber:1,goodwill:1,moat:1};" in text)
check("v2.1 问答最长关键词优先（防短词抢意图）",
      "if(kw.length>best&&q.indexOf(kw)>=0)" in text and "最长关键词优先" in text)
check("v3.0 雷达六维取真实来源无假值",
      "localStorage.getItem('arr_concept_srs')" in text and
      "localStorage.getItem('arr_industry_checklist')" in text and "radarValues()" in text)
check("v3.0 成就 ≥6 枚", text.count("hint:'") >= 6, "count=%d" % text.count("hint:'"))
check("v3.0 概念卡 ≥22（含 PE/PB 估值常识）",
      text.count("{id:'") >= 22, "count=%d" % text.count("{id:'"))
check("v3.0 路线图点亮", '<div class="rm-node done"><div class="v">v3.0 每天十分钟' in text)
check("v3.0 init 调用 DailySystem.init",
      re.search(r"CompanyStory\.init\(\);[\s\S]{0,80}DailySystem\.init\(\);", text) is not None)
check("v3.0 不新增外部依赖", "<script src" not in text and "cdn." not in text)

# 6. CRLF 行尾（契约硬约束）
raw = HTML.read_bytes() if HTML.exists() else b""
lone = raw.count(b"\n") - raw.count(b"\r\n")
check("CRLF 无孤立 LF", lone == 0, "lone_LF=%d" % lone)

# 7. CSV：存在 + BOM + 行数与 SNAPSHOT market 一致
check("market CSV 存在", CSV.exists(), CSV)
if CSV.exists() and snap.get("market"):
    cb = CSV.read_bytes()
    check("CSV 带 UTF-8 BOM", cb[:3] == b"\xef\xbb\xbf")
    n_csv = len([l for l in cb.decode("utf-8-sig").splitlines() if l.strip()]) - 1
    check("CSV 数据行数 = SNAPSHOT market (%d)" % len(snap["market"]),
          n_csv == len(snap["market"]), "csv=%d snap=%d" % (n_csv, len(snap["market"])))

# 8. JSON 快照文件：存在 + market 行数与内嵌一致
check("SNAPSHOT_DATA.json 存在", JSONF.exists(), JSONF)
if JSONF.exists() and snap.get("market"):
    try:
        jd = json.loads(JSONF.read_text(encoding="utf-8"))
        check("JSON market 行数 = 内嵌 SNAPSHOT",
              len(jd.get("market", [])) == len(snap["market"]),
              "json=%d html=%d" % (len(jd.get("market", [])), len(snap["market"])))
    except json.JSONDecodeError as e:
        check("解析 SNAPSHOT_DATA.json", False, e)

print("\n===== 完成：%d 项失败 =====" % len(fails))

if fails:
    print("自检未通过，不启动页面。失败项：")
    for f in fails:
        print("  - " + f)
    sys.exit(1)

if "--check-only" in sys.argv:
    print("--check-only：跳过启动。")
else:
    print("自检通过，正在打开页面：%s" % HTML)
    webbrowser.open(HTML.as_uri())
