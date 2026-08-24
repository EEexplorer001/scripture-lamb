from scripturelamb import client


def test_config_defaults():
    assert client.OLLAMA.startswith("http")
    assert client.CHAT_MODEL          # 非空
    assert client.EMBED_MODEL == "bge-m3"


def test_callables_exist():
    assert callable(client.post)
    assert callable(client.chat)
    assert callable(client.embed)
