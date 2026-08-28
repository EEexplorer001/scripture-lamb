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
    assert "seed" not in opts                          # 不固定 seed → 每次随机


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


def test_chat_full_omits_tools_when_none(monkeypatch):
    sent = {}

    def fake_post(path, payload):
        sent["p"] = payload
        return {"message": {"content": "ok"}}
    monkeypatch.setattr(client, "post", fake_post)
    client.chat_full([{"role": "user", "content": "hi"}])
    assert "tools" not in sent["p"]                     # 无工具时不带 tools 字段
