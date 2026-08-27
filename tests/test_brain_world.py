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
