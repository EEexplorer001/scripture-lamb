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
