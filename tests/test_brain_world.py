from scripturelamb.brain import world


def test_disabled_returns_none_without_calling_fetch(monkeypatch):
    monkeypatch.delenv("WORLD_SENSE", raising=False)
    # 关着:即便 fetch 会给值,也返回 None(连 fetch 都不该调,更不联网)
    assert world.now_weather(fetch=lambda: "晴 24°C") is None


def test_enabled_uses_fetch(monkeypatch):
    monkeypatch.setenv("WORLD_SENSE", "1")
    assert world.now_weather(fetch=lambda: "多云 22°C") == "多云 22°C"


def test_fetch_error_returns_none(monkeypatch):
    monkeypatch.setenv("WORLD_SENSE", "1")

    def boom():
        raise RuntimeError("net down")
    assert world.now_weather(fetch=boom) is None


def test_enabled_flag(monkeypatch):
    monkeypatch.setenv("WORLD_SENSE", "1")
    assert world.enabled() is True
    monkeypatch.setenv("WORLD_SENSE", "0")
    assert world.enabled() is False


def test_runtime_override_beats_env(monkeypatch):
    # 页面运行时开关优先于 env(热更新);None 时回退 env
    monkeypatch.setenv("WORLD_SENSE", "0")
    try:
        world.set_runtime(True)
        assert world.enabled() is True and world.tools_enabled() is True
        world.set_runtime(False)
        assert world.enabled() is False
        world.set_runtime(None)                 # 回退 env(=0)
        assert world.enabled() is False
    finally:
        world.set_runtime(None)                 # 复位,别泄漏到其它测试


# ---- 上网搜索(工具调用)----

_BING_HTML = '''
<li class="b_algo" data-id iid=SERP.1><h2 class="b_topTitle"><a href="u1">标普500指数 - 维基百科</a></h2>
<div class="b_caption"><p>标准普尔500指数记录500家美国上市公司股价。</p></div></div></li>
<li class="b_algo"><h2><a href="u2">标普500今日行情</a></h2>
<div class="b_caption"><p>最新点位约 5,600 点。</p></div></div></li>
'''


def test_parse_bing_extracts_title_and_snippet():
    r = world._parse_bing(_BING_HTML)
    assert len(r) == 2
    assert r[0][0] == "标普500指数 - 维基百科"
    assert "500家" in r[0][1]
    assert r[1][0] == "标普500今日行情" and "5,600" in r[1][1]


def test_parse_bing_bad_html_is_empty():
    assert world._parse_bing("<html>no results here</html>") == []
    assert world._parse_bing("") == []


def test_parse_bing_filters_dictionary_junk():
    # Bing 对"标普500"劫持成"标"字典结果 → 过滤掉,保留真结果
    htmlx = ('<li class="b_algo"><h2><a>標 biāo - 汉典</a></h2>'
             '<div class="b_caption"><p>字典释义</p></div></div></li>'
             '<li class="b_algo"><h2><a>标普500指数实时行情_英为财情</a></h2>'
             '<div class="b_caption"><p>标普500最新走势</p></div></div></li>')
    r = world._parse_bing(htmlx)
    assert len(r) == 1 and "英为财情" in r[0][0]         # 字典被滤,真结果留下


def test_tools_enabled_follows_world_sense(monkeypatch):
    monkeypatch.setenv("WORLD_SENSE", "1")
    assert world.tools_enabled() is True
    monkeypatch.setenv("WORLD_SENSE", "0")
    assert world.tools_enabled() is False


def test_web_search_formats_results(monkeypatch):
    monkeypatch.setattr(world, "_bing", lambda q, k=4: [("标普500", "5,600 点"), ("解释", "")])
    out = world.web_search("标普500", backend="bing")
    assert "标普500:5,600 点" in out and "- 解释" in out


def test_web_search_no_results_is_honest(monkeypatch):
    monkeypatch.setattr(world, "_bing", lambda q, k=4: [])
    out = world.web_search("不存在的东西", backend="bing")
    assert "没有查到" in out                              # 老实说没查到,不编


def test_web_search_swallows_errors(monkeypatch):
    def boom(q, k=4):
        raise RuntimeError("net down")
    monkeypatch.setattr(world, "_bing", boom)
    assert "没有查到" in world.web_search("x", backend="bing")   # 抓取失败也不崩


def test_service_backend_parses_json(monkeypatch):
    monkeypatch.setenv("SEARCH_SERVICE_URL", "https://x.workers.dev")

    class FakeResp:
        def read(self):
            return b'{"results":[{"title":"\xe6\xa0\x87\xe6\x99\xae500","snippet":"5600"}]}'
    monkeypatch.setattr(world.urllib.request, "urlopen", lambda req, timeout=0: FakeResp())
    out = world.web_search("标普500", backend="service")
    assert "标普500:5600" in out


def test_run_backend_falls_back_to_bing_without_config(monkeypatch):
    monkeypatch.delenv("SEARCH_SERVICE_URL", raising=False)
    monkeypatch.setattr(world, "SEARCH_SERVICE_URL", "")
    monkeypatch.setattr(world, "_bing", lambda q, k=4: [("兜底", "bing")])
    assert world._run_backend("q", 4, "service") == [("兜底", "bing")]   # 没配服务 → 退 bing


def test_search_notifier_fires(monkeypatch):
    seen = []
    monkeypatch.setattr(world, "_run_backend", lambda q, k, b: [("t", "s")])
    world.set_search_notifier(lambda q: seen.append(q))
    try:
        world.web_search("标普500", backend="bing")
        assert seen == ["标普500"]                       # 搜索时通知前端(#9)
    finally:
        world.set_search_notifier(None)


def test_run_tool_dispatches_web_search(monkeypatch):
    monkeypatch.setattr(world, "web_search", lambda q, **kw: f"搜索:{q}")
    assert world.run_tool("web_search", {"query": "天气"}) == "搜索:天气"
    assert "未知工具" in world.run_tool("nope", {})
