from scripturelamb import client


def test_config_defaults():
    assert client.OLLAMA.startswith("http")
    assert client.CHAT_MODEL          # 非空
    assert client.EMBED_MODEL == "bge-m3"


def test_callables_exist():
    assert callable(client.post)
    assert callable(client.chat)
    assert callable(client.embed)


def test_chat_sends_num_ctx(monkeypatch):
    sent = {}

    def fake_post(path, payload):
        sent["p"] = payload
        return {"message": {"content": "x"}}
    monkeypatch.setattr(client, "post", fake_post)
    client.chat([{"role": "user", "content": "hi"}])
    assert sent["p"]["options"]["num_ctx"] == client.NUM_CTX


def test_chat_sends_sampling_params(monkeypatch):
    sent = {}

    def fake_post(path, payload):
        sent["p"] = payload
        return {"message": {"content": "x"}}
    monkeypatch.setattr(client, "post", fake_post)
    client.chat([{"role": "user", "content": "hi"}])
    opts = sent["p"]["options"]
    assert opts["temperature"] == client.TEMPERATURE and opts["top_p"] == client.TOP_P
    assert opts["num_predict"] == client.NUM_PREDICT   # 回复长度上限
    assert "seed" not in opts                          # 不固定 seed → 每次随机


def test_set_runtime_overrides_options():
    try:
        client.set_runtime(temperature=0.3, num_predict=80)
        opts = client._options()
        assert opts["temperature"] == 0.3 and opts["num_predict"] == 80
    finally:
        client._RT["temperature"] = None
        client._RT["num_predict"] = None               # 复位,别泄漏


def test_chat_full_returns_message_with_tool_calls(monkeypatch):
    tc = [{"function": {"name": "web_search", "arguments": {"query": "标普500"}}}]

    def fake_post(path, payload):
        return {"message": {"content": "", "tool_calls": tc}}
    monkeypatch.setattr(client, "post", fake_post)
    msg = client.chat_full([{"role": "user", "content": "查一下"}], tools=[{"x": 1}])
    assert msg["tool_calls"] == tc                     # 返回完整 message(含 tool_calls)


def test_chat_full_passes_tools_and_num_ctx(monkeypatch):
    sent = {}

    def fake_post(path, payload):
        sent["p"] = payload
        return {"message": {"content": "ok"}}
    monkeypatch.setattr(client, "post", fake_post)
    client.chat_full([{"role": "user", "content": "hi"}], tools=[{"t": 1}])
    assert sent["p"]["tools"] == [{"t": 1}]
    assert sent["p"]["options"]["num_ctx"] == client.NUM_CTX


def test_parse_stream_line():
    assert client._parse_stream_line('{"message":{"content":"hi"},"done":false}') == ("hi", False)
    assert client._parse_stream_line('{"message":{"content":""},"done":true}') == ("", True)
    assert client._parse_stream_line("") == (None, False)
    assert client._parse_stream_line("garbage") == (None, False)


def test_chat_stream_yields_deltas(monkeypatch):
    lines = ['{"message":{"content":"神"},"done":false}\n'.encode("utf-8"),
             '{"message":{"content":"爱"},"done":false}\n'.encode("utf-8"),
             '{"message":{"content":""},"done":true}\n'.encode("utf-8")]

    class FakeResp:
        def __enter__(self):
            return iter(lines)

        def __exit__(self, *a):
            return False
    monkeypatch.setattr(client.urllib.request, "urlopen", lambda req, timeout=0: FakeResp())
    assert list(client.chat_stream([{"role": "user", "content": "x"}])) == ["神", "爱"]


def test_chat_full_omits_tools_when_none(monkeypatch):
    sent = {}

    def fake_post(path, payload):
        sent["p"] = payload
        return {"message": {"content": "ok"}}
    monkeypatch.setattr(client, "post", fake_post)
    client.chat_full([{"role": "user", "content": "hi"}])
    assert "tools" not in sent["p"]                     # 无工具时不带 tools 字段
