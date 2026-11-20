r"""analyzer.py（智谱 GLM map-reduce 带读主路径）mock 单元测试。

TASK-0081（夜班优化项 OP-04）。覆盖 chat 重试 / prompt 组装 /
analyze_company 与 analyze_industry 编排 / client 配置 / fail-loud 哨兵，
共 24 例。

运行方式（仓库根目录 D:\code\tool_box 下执行）：

    python -X utf8 -m unittest discover -s tools/annual_report_reader/tests -t tools/annual_report_reader -p "test_*.py" -v

夜班红线对照（docs/night_ops.md）：
1. 零真实 GLM 调用（fail-loud）：AnalyzerTestBase.setUp 把真实
   openai.resources.chat.completions.Completions.create 打成 AssertionError
   哨兵——任何绕过 mock 的真实调用在网络发出前立即失败；chat 会把它当
   普通异常捕获重试并最终转为 LLMError（用例固化该形态）。
2. 不读 Windows 注册表、不改 os.environ：_key_from_registry /
   _resolve_api_key 一律 mock，绝不真调（含 non-nt 分支也不直测）。
3. 不读写真实 data/：extractor.build_context / chunk_context /
   extract_financials / financial_table_md 全部 mock，pages/ranges/fin 均
   由内存构造；测试文件无任何磁盘输出。
4. time.sleep 全局 patch：chat 退避重试不真实等待（否则全失败路径真睡 12s）。
5. selfcheck.py 不被收集也不被导入（discover 仅匹配 tests/ 下 test_*.py，
   本文件不 import 它）。

与任务覆盖建议的差异（按源码实际结构，逐条说明）：
- "_map_prompt" 不是函数而是模块级模板字符串 _MAP_PROMPT，按模板
  .format() 组装结果断言。
- "某章节 LLM 失败 → 降级占位不中断全报告"：源码无此逻辑，analyze_company
  的 map 循环中 chat 抛 LLMError 直接向上传播（analyzer.py L137-145 无
  try/except）——用例固化为"失败即传播"现状，防未来静默变更。
- "analyze_industry 单公司失败不拖垮整体"：源码无此逻辑，materials 仅做
  字符串拼接后一次 chat（失败隔离在调用方 industry.py，不在本文件范围）。
- "retries=0"：range(0) 空循环 → LLMError("LLM 调用失败：None")，消息带
  None 观感差但为现状，固化为现状（观察，不算缺陷）。
- cli=None 分支：必须 patch analyzer.client（否则真调 _resolve_api_key
  触碰 os.environ / 注册表，违反红线 2）。

已记录未修的产品缺陷/观察（只记录，不修）：
- chat 的 except Exception 过宽：AssertionError（含 fail-loud 哨兵）也会
  被吞掉重试 3 次，最终以 LLMError 呈现——真实网络可被阻断，但编程错误
  与网络错误不可区分（源码 L81-83）。
- summaries 截断 48000 是硬切（summaries[:48000]），可能切在多字节字符
  或摘要行中间，无任何提示（analyzer.py L147-148）。
- _reduce_prompt 的政策解读指令中"业绩带读""风险"使用全角引号硬编码，
  与章节标题字符串无引用关系，章节改名时该行不会联动（维护性观察）。
"""

import sys
import unittest
from pathlib import Path
from unittest import mock

import openai
from openai.resources.chat.completions import Completions

HERE = Path(__file__).resolve().parent
TOOL_DIR = HERE.parent
if str(TOOL_DIR) not in sys.path:
    sys.path.insert(0, str(TOOL_DIR))

import analyzer  # noqa: E402
import extractor  # noqa: E402

FAIL_LOUD_MSG = "零真实 GLM 调用红线（tests/test_analyzer.py fail-loud 哨兵）"

META = {"name": "贵州茅台", "code": "600519", "year": "2025",
        "industry": "食品饮料", "title": "贵州茅台2025年年度报告",
        "ann_date": "2026-04-01"}

REDUCE_BODY = ("## 30 秒速览\n- 主业稳、分红高\n<<<FIN_TABLE>>>\n"
               "## 业绩带读\n- 营收个位数增长\n")


def _resp(content):
    """构造形如 resp.choices[0].message.content 的 completions 响应对象。"""
    r = mock.MagicMock()
    r.choices = [mock.MagicMock()]
    r.choices[0].message.content = content
    return r


class AnalyzerTestBase(unittest.TestCase):
    """公共夹具：fail-loud 哨兵 + time.sleep patch（速度与红线双保险）。"""

    def setUp(self):
        # 红线：真实 OpenAI create 一旦被调立即失败（网络发出前拦截）
        p = mock.patch.object(Completions, "create",
                              side_effect=AssertionError(FAIL_LOUD_MSG))
        p.start()
        self.addCleanup(p.stop)
        # chat 失败路径的退避等待不真实执行
        sp = mock.patch("time.sleep")
        self.sleep_mock = sp.start()
        self.addCleanup(sp.stop)

    def make_cli(self, side_effects=None, content=None):
        """构造 mock OpenAI client；side_effects 优先，否则固定 content。"""
        cli = mock.MagicMock()
        if side_effects is not None:
            cli.chat.completions.create.side_effect = side_effects
        else:
            cli.chat.completions.create.return_value = _resp(content)
        return cli

    @staticmethod
    def prompts_of(cli):
        """按调用顺序取出每次 create 收到的 prompt 文本。"""
        return [c.kwargs["messages"][0]["content"]
                for c in cli.chat.completions.create.call_args_list]


class TestChat(AnalyzerTestBase):
    """覆盖 6：chat() 正常返回、重试计数、退避节奏、耗尽报错。"""

    def test_chat_success_returns_content_and_params(self):
        """正常路径：返回 content；create 收到 model/messages/temperature=0.3"""
        cli = self.make_cli(content="第一页要点")
        out = analyzer.chat(cli, "glm-4-flash", "请摘要")
        self.assertEqual(out, "第一页要点")
        cli.chat.completions.create.assert_called_once_with(
            model="glm-4-flash",
            messages=[{"role": "user", "content": "请摘要"}],
            temperature=0.3)
        self.sleep_mock.assert_not_called()

    def test_chat_first_raises_then_second_succeeds(self):
        """首次超时 → 重试第二次成功；create 共 2 次，退避 sleep 一次(2s)"""
        cli = self.make_cli(side_effects=[
            TimeoutError("net down"), _resp("重试成功")])
        out = analyzer.chat(cli, "glm-4-flash", "p")
        self.assertEqual(out, "重试成功")
        self.assertEqual(cli.chat.completions.create.call_count, 2)
        self.sleep_mock.assert_called_once_with(2)

    def test_chat_empty_content_is_retried(self):
        """content 为 None 或空串：按"空回复"处理进入重试，第二次成功"""
        for empty in (None, ""):
            with self.subTest(empty=empty):
                cli = self.make_cli(side_effects=[_resp(empty), _resp("ok")])
                self.assertEqual(analyzer.chat(cli, "m", "p"), "ok")
                self.assertEqual(cli.chat.completions.create.call_count, 2)

    def test_chat_retries_exhausted_backoff_sequence(self):
        """retries=3 全失败：create 3 次，退避 2/4/6s，最终抛 LLMError"""
        cli = self.make_cli(side_effects=[RuntimeError("boom")] * 3)
        with self.assertRaises(analyzer.LLMError):
            analyzer.chat(cli, "m", "p", retries=3)
        self.assertEqual(cli.chat.completions.create.call_count, 3)
        self.assertEqual(
            [c.args[0] for c in self.sleep_mock.call_args_list], [2, 4, 6])

    def test_chat_error_message_carries_last_exception(self):
        """LLMError 消息含"LLM 调用失败"与最后一次原始异常信息（可排查）"""
        cli = self.make_cli(side_effects=[ValueError("原始原因X")] * 2)
        with self.assertRaises(analyzer.LLMError) as cm:
            analyzer.chat(cli, "m", "p", retries=2)
        self.assertIn("LLM 调用失败", str(cm.exception))
        self.assertIn("原始原因X", str(cm.exception))

    def test_chat_retries_zero_uses_empty_loop(self):
        """retries=0：空循环，create 不被调，直接 LLMError（现状：消息带 None）"""
        cli = self.make_cli(content="不应被读到")
        with self.assertRaises(analyzer.LLMError) as cm:
            analyzer.chat(cli, "m", "p", retries=0)
        cli.chat.completions.create.assert_not_called()
        self.assertEqual(str(cm.exception), "LLM 调用失败：None")


class TestPrompts(AnalyzerTestBase):
    """覆盖 4：_MAP_PROMPT 模板与 _reduce_prompt 组装（政策块两种形态）。"""

    def test_map_prompt_format_contains_sections_and_chunk(self):
        """map 模板 format 成功：三类 ### 小节 + 分红列表项、页码区间、原文块"""
        p = analyzer._MAP_PROMPT.format(year="2025", p1=3, p2=5,
                                        sec="管理层讨论与分析",
                                        chunk="【原文块内容】")
        self.assertIn("《2025年年度报告》的第 3-5 页（章节：管理层讨论与分析）", p)
        # 源码模板：前三个小节合写在 "输出 markdown（### a / ### b / ### c）" 一行，
        # 分红回报是独立列表项 "- 分红与股东回报："，并非第四个 ### 小节
        for sec in ("### 业务与经营", "### 业绩", "### 风险与重要事项",
                    "- 分红与股东回报："):
            self.assertIn(sec, p)
        self.assertIn("【原文块内容】", p)

    def test_map_prompt_has_no_fabrication_rule(self):
        """map 模板含反幻觉指令：数字照抄原文并标注 PDF 页码、禁止编造"""
        self.assertIn("关键数字照抄原文并注明（PDF第X页）", analyzer._MAP_PROMPT)
        self.assertIn("不要推测和编造", analyzer._MAP_PROMPT)

    def test_reduce_prompt_without_policy_block(self):
        """无 policy_context：不含政策块；meta 四要素/财务表/摘录/固定结构齐全"""
        p = analyzer._reduce_prompt(
            dict(META), "| 财务表 |", "### 摘录（第一节）\n- 要点1")
        self.assertNotIn("【国家政策背景", p)
        self.assertIn("《贵州茅台（600519）2025年年度报告带读》", p)
        self.assertIn("申万行业：食品饮料", p)
        self.assertIn("| 财务表 |", p)
        self.assertIn("### 摘录（第一节）", p)
        for sec in ("## 30 秒速览", "## 业绩带读", "## 业务与经营",
                    "## 风险与重要事项", "## 分红与股东回报",
                    "## 行情视角", "## 页码索引"):
            self.assertIn(sec, p)
        self.assertIn("<<<FIN_TABLE>>>", p)
        self.assertIn("严禁编造", p)

    def test_reduce_prompt_with_policy_block(self):
        """有 policy_context：政策文本注入政策块，并要求结合背景解读"""
        p = analyzer._reduce_prompt(
            dict(META, policy_context="乡村振兴政策加码"),
            "| fin |", "summaries")
        self.assertIn("【国家政策背景（由用户提供）】", p)
        self.assertIn("乡村振兴政策加码", p)
        self.assertIn("结合上述政策背景解读", p)


class TestAnalyzeCompany(AnalyzerTestBase):
    """覆盖 7：analyze_company map-reduce 编排、占位替换、截断、进度回调。"""

    def _patch_extractor(self, ctxs=None, chunks_by_title=None):
        """mock extractor 四个函数；返回 build_context/chunk_context mock。"""
        ctxs = ctxs if ctxs is not None else [
            {"title": "管理层讨论与分析", "pages": ["MD&A 文本"],
             "start": 3, "end": 5},
            {"title": "重要事项", "pages": ["事项文本"], "start": 6, "end": 7}]
        chunks_by_title = chunks_by_title or {}
        bc = mock.patch.object(extractor, "build_context",
                               return_value=ctxs)
        cc = mock.patch.object(
            extractor, "chunk_context",
            side_effect=lambda ctx: chunks_by_title.get(ctx["title"], [
                {"text": f"<{ctx['title']}>",
                 "start": ctx["start"], "end": ctx["end"]}]))
        ef = mock.patch.object(extractor, "extract_financials",
                               return_value=({"营业收入": {
                                   "current": 1.5e11, "previous": 1.4e11,
                                   "yoy": 7.1, "yoy_stated": True}}, 4))
        ft = mock.patch.object(extractor, "financial_table_md",
                               return_value="| 已核实财务表 |")
        for p in (bc, cc, ef, ft):
            p.start()
            self.addCleanup(p.stop)
        return ctxs

    def _make_map_reduce_cli(self, reduce_body=REDUCE_BODY):
        """chat mock：map prompt 返回带章节名的固定摘要，reduce 返回报告体。"""
        def fake_create(model=None, messages=None, **kw):
            prompt = messages[0]["content"]
            if "30 秒速览" in prompt:  # _reduce_prompt 特有锚点
                return _resp(reduce_body)
            return _resp(f"MAP摘要[{prompt[:30]}]")
        cli = mock.MagicMock()
        cli.chat.completions.create.side_effect = fake_create
        return cli

    def test_full_orchestration_map_reduce_and_report_shape(self):
        """2 章节 2 块：chat 3 次（2 map + 1 reduce）；头/占位替换/免责声明齐全"""
        ctxs = self._patch_extractor()
        cli = self._make_map_reduce_cli()
        pages, ranges = ["p0", "p1"], [{"title": "管理层讨论与分析",
                                        "start": 1, "end": 7}]
        report = analyzer.analyze_company(META, pages, ranges,
                                          "glm-4-flash", cli=cli)
        # map 次数与 prompt 注入：每块一条 _MAP_PROMPT，章节名与块文本可见
        prompts = self.prompts_of(cli)
        self.assertEqual(cli.chat.completions.create.call_count, 3)
        for title, _ in ((ctxs[0]["title"], 0), (ctxs[1]["title"], 1)):
            self.assertIn(f"章节：{title}", prompts[0] + prompts[1])
            self.assertIn(f"<{title}>", prompts[0] + prompts[1])
        # reduce prompt 含摘要与财务表
        reduce_prompt = prompts[-1]
        self.assertIn("30 秒速览", reduce_prompt)
        self.assertIn("MAP摘要", reduce_prompt)
        self.assertIn("| 已核实财务表 |", reduce_prompt)
        # build_context / chunk_context 收到内存构造的 pages/ranges 原样透传
        extractor.build_context.assert_called_once_with(pages, ranges)
        self.assertEqual(extractor.chunk_context.call_count, len(ctxs))
        # 报告形状：head + body（占位符已替换）+ 免责声明
        self.assertTrue(report.startswith(
            "# 贵州茅台（600519）2025 年年报带读\n\n"))
        self.assertIn("> 行业：食品饮料 ｜ 年报标题：贵州茅台2025年年度报告"
                      " ｜ 披露日期：2026-04-01", report)
        self.assertNotIn("<<<FIN_TABLE>>>", report)  # 占位符被替换
        self.assertIn("## 30 秒速览\n- 主业稳、分红高\n| 已核实财务表 |",
                      report)  # 原位替换而非尾部追加
        self.assertTrue(report.endswith(analyzer.DISCLAIMER))
        self.assertIn("不构成任何投资建议", report)

    def test_no_placeholder_appends_fin_table(self):
        """LLM 未输出 <<<FIN_TABLE>>>：财务表追加正文尾部（现状：body 尾自带
        \\n，叠加源码 "\\n\\n" 拼接产生 3 连换行，一并固化）"""
        self._patch_extractor()
        cli = self._make_map_reduce_cli(
            reduce_body="## 30 秒速览\n- 没有占位符\n")
        report = analyzer.analyze_company(META, [], [], "m", cli=cli)
        self.assertIn("## 30 秒速览\n- 没有占位符\n\n\n| 已核实财务表 |",
                      report)

    def test_summaries_truncated_at_48000(self):
        """摘要合计超 48000 字：reduce prompt 被硬切（现状）。

        注意：summaries 每段带中文页眉前缀，截断是全局硬切，prompt 内不存在
        恰好 48000 的连续字符段——故用「prompt 总长上界 + 大段存在/超限不存在」
        三条行为断言替代精确字符对齐（精确断言脆弱，已在验证中排除）。
        """
        self._patch_extractor(ctxs=[  # 单 ctx 单块：1 map + 1 reduce
            {"title": "第一节", "pages": ["t"], "start": 0, "end": 1}])
        big = "A" * 60000  # 远超 48000，必触发截断
        prompts = []

        def capture(**kw):
            prompts.append(kw["messages"][0]["content"])
            return _resp(big if "请只依据原文" in kw["messages"][0]["content"]
                         else REDUCE_BODY)
        cli = self.make_cli()
        cli.chat.completions.create.side_effect = capture
        analyzer.analyze_company(META, [], [], "m", cli=cli)
        self.assertEqual(cli.chat.completions.create.call_count, 2)
        reduce_prompt = prompts[-1]
        self.assertLess(len(reduce_prompt), 50000)  # 48000 截断 + 模板余量
        self.assertIn("A" * 47000, reduce_prompt)   # 截断点前的大段摘要仍在
        self.assertNotIn("A" * 49000, reduce_prompt)  # 超限部分被硬切丢弃

    def test_uses_client_when_cli_absent(self):
        """cli=None：调用 analyzer.client() 建客户端并以它完成全部 chat"""
        self._patch_extractor()  # 默认 2 ctx → 2 map + 1 reduce = 3 次 chat
        auto_cli = self._make_map_reduce_cli()
        with mock.patch.object(analyzer, "client",
                               return_value=auto_cli) as mk:
            report = analyzer.analyze_company(META, [], [], "glm-4-flash")
        mk.assert_called_once_with()
        self.assertEqual(auto_cli.chat.completions.create.call_count, 3)
        self.assertIn("## 30 秒速览", report)

    def test_progress_callback_receives_map_logs(self):
        """progress 回调逐块收到"GLM 摘要：章节 第x-y页"，最后有汇总行"""
        ctxs = self._patch_extractor(ctxs=[
            {"title": "管理层讨论与分析", "pages": ["t"],
             "start": 3, "end": 5}])
        cli = self._make_map_reduce_cli()
        progress = mock.MagicMock()
        analyzer.analyze_company(META, [], [], "m", cli=cli,
                                 progress=progress)
        logged = [c.args[0] for c in progress.call_args_list]
        self.assertIn(f"  GLM 摘要：{ctxs[0]['title']} 第4-6页", logged)
        self.assertIn("  GLM 汇总生成报告...", logged)

    def test_map_failure_propagates_no_degradation(self):
        """现状固化：map 中某块 chat 抛 LLMError → 直接传播，无降级占位"""
        self._patch_extractor(ctxs=[
            {"title": "管理层讨论与分析", "pages": ["t"],
             "start": 3, "end": 5}])
        cli = self.make_cli(side_effects=analyzer.LLMError("LLM 调用失败：超时"))
        with self.assertRaises(analyzer.LLMError):
            analyzer.analyze_company(META, [], [], "m", cli=cli)
        # create 3 次 = chat 内部自重试 3 次全败；异常随后穿透 analyze_company，
        # 不产生任何降级占位章节（现状固化）
        self.assertEqual(cli.chat.completions.create.call_count, 3)

    def test_policy_context_reaches_reduce_prompt(self):
        """policy_context 参数：经 meta 注入 reduce prompt 的政策块"""
        self._patch_extractor()
        cli = self._make_map_reduce_cli()
        analyzer.analyze_company(META, [], [], "m", cli=cli,
                                 policy_context="以旧换新补贴扩围")
        reduce_prompt = self.prompts_of(cli)[-1]
        self.assertIn("以旧换新补贴扩围", reduce_prompt)
        self.assertIn("【国家政策背景（由用户提供）】", reduce_prompt)


class TestAnalyzeIndustry(AnalyzerTestBase):
    """覆盖 3：analyze_industry 材料拼接、报告形状、空材料现状。"""

    MATERIALS = [
        {"name": "贵州茅台", "code": "600519",
         "fin_md": "| 茅台财务表 |", "digest": "- 茅台看点"},
        {"name": "五粮液", "code": "000858",
         "fin_md": "| 五粮液财务表 |", "digest": "- 五粮液看点"},
    ]

    def test_prompt_contains_material_blocks_and_counts(self):
        """2 家公司：prompt 含 n=2、每家 name/code/财务表/要点三段式块"""
        cli = self.make_cli(content="## 行业景气度\n- 景气回升")
        out = analyzer.analyze_industry("食品饮料", "2025", self.MATERIALS,
                                        "glm-4-flash", cli=cli)
        prompt = self.prompts_of(cli)[0]
        self.assertIn("2025 年 食品饮料 行业 2 家龙头公司", prompt)
        for m in self.MATERIALS:
            self.assertIn(f"### {m['name']}（{m['code']}）", prompt)
            self.assertIn(f"【已核实财务数据】\n{m['fin_md']}", prompt)
            self.assertIn(f"【带读要点】\n{m['digest']}", prompt)
        for sec in ("## 行业景气度", "## 龙头公司对比", "## 分歧与个股逻辑"):
            self.assertIn(sec, prompt)
        self.assertEqual(cli.chat.completions.create.call_count, 1)
        self.assertIn("## 行业景气度", out)

    def test_report_shape_head_body_disclaimer(self):
        """报告形状：# 行业标题头 + LLM 正文 + 免责声明，顺序拼接"""
        cli = self.make_cli(content="正文XYZ")
        out = analyzer.analyze_industry("银行", "2024", self.MATERIALS[:1],
                                        "glm-4-flash", cli=cli)
        self.assertTrue(out.startswith(
            "# 银行 行业龙头年报对比（2024 年报）\n\n"))
        self.assertIn("正文XYZ", out)
        self.assertTrue(out.endswith(analyzer.DISCLAIMER))

    def test_empty_materials_still_calls_llm(self):
        """现状固化：materials=[] 不拦截，n=0 仍发起一次 chat"""
        cli = self.make_cli(content="空")
        out = analyzer.analyze_industry("银行", "2025", [], "m", cli=cli)
        prompt = self.prompts_of(cli)[0]
        self.assertIn("0 家龙头公司", prompt)
        self.assertEqual(cli.chat.completions.create.call_count, 1)
        self.assertIn("空", out)


class TestClientConfig(AnalyzerTestBase):
    """覆盖 2：client() key 缺失报错 / 有 key 构造参数（key 解析函数全 mock）。"""

    def test_missing_key_raises_with_actionable_message(self):
        """key 解析为空：LLMError 文案含 ZHIPU_API_KEY 与 setx 指引，不建 client"""
        with mock.patch.object(analyzer, "_resolve_api_key",
                               return_value="") as rk:
            with mock.patch.object(analyzer, "OpenAI") as mk_openai:
                with self.assertRaises(analyzer.LLMError) as cm:
                    analyzer.client()
        rk.assert_called_once_with()
        mk_openai.assert_not_called()  # 先报错，绝不构造 OpenAI 对象
        msg = str(cm.exception)
        self.assertIn("ZHIPU_API_KEY", msg)
        self.assertIn("setx ZHIPU_API_KEY", msg)

    def test_key_present_builds_openai_with_bigmodel_base_url(self):
        """key 存在：OpenAI 以 api_key/base_url 构造并原样返回该实例"""
        with mock.patch.object(analyzer, "_resolve_api_key",
                               return_value="test-key-xyz") as rk:
            with mock.patch.object(analyzer, "OpenAI") as mk_openai:
                cli = analyzer.client()
        rk.assert_called_once_with()
        mk_openai.assert_called_once_with(api_key="test-key-xyz",
                                          base_url=analyzer.BASE_URL)
        self.assertIs(cli, mk_openai.return_value)


class TestFailLoud(AnalyzerTestBase):
    """覆盖 2：真实 OpenAI create 哨兵生效（含误用真实 client 时仍被拦截）。"""

    def test_real_completions_create_is_bugged(self):
        """哨兵直证：真实 Completions.create 被调即 AssertionError，不发网络"""
        with self.assertRaisesRegex(AssertionError, "零真实 GLM 调用红线"):
            Completions.create(object(), model="glm-4-flash",
                               messages=[{"role": "user", "content": "hi"}])

    def test_chat_with_real_client_blocks_real_call(self):
        """误把真实 OpenAI client 传给 chat：哨兵拦截 3 次 → LLMError（现状：
        chat 的宽 except 把 AssertionError 当普通异常吞掉重试，观察已记录）"""
        real_cli = openai.OpenAI(api_key="dummy-not-a-real-key",
                                 base_url=analyzer.BASE_URL)
        with self.assertRaises(analyzer.LLMError):
            analyzer.chat(real_cli, analyzer.DEFAULT_MODEL, "ping")
        self.assertEqual(
            real_cli.chat.completions.create.call_count, 3)  # 3 次全被哨兵拦截
        self.sleep_mock.assert_called()  # 退避逻辑照走（已被 patch，不真睡）


if __name__ == "__main__":
    unittest.main(verbosity=2)
