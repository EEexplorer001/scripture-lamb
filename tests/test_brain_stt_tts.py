from scripturelamb.brain import stt, tts


def test_tts_available_true_if_piper_or_say(monkeypatch):
    monkeypatch.setattr(tts, "_piper_available", lambda: False)
    monkeypatch.setattr(tts, "_say_available", lambda: True)
    assert tts.available() is True                       # 有 say 就行(macOS)
    monkeypatch.setattr(tts, "_say_available", lambda: False)
    assert tts.available() is False                      # 两个后端都没有


def test_stt_available_reflects_binary(monkeypatch):
    monkeypatch.setattr(stt, "_which", lambda: None)
    assert stt.available() is False


def test_stt_transcribe_raises_when_unavailable(monkeypatch):
    monkeypatch.setattr(stt, "_which", lambda: None)
    try:
        stt.transcribe(b"\x00\x00", 16000)
        assert False, "should have raised"
    except RuntimeError:
        pass


def test_tts_synthesize_raises_when_no_backend(monkeypatch):
    monkeypatch.setattr(tts, "_piper_available", lambda: False)
    monkeypatch.setattr(tts, "_say_available", lambda: False)
    try:
        tts.synthesize("你好")
        assert False, "should have raised"
    except RuntimeError:
        pass


def test_tts_say_backend_builds_command(monkeypatch):
    # 无 piper 时走 say:构造 say 命令、返回文件字节(不真调系统,打桩 subprocess)
    monkeypatch.setattr(tts, "_piper_available", lambda: False)
    monkeypatch.setattr(tts, "_say_available", lambda: True)
    calls = []

    def fake_run(cmd, **kw):
        calls.append(cmd)
        # 模拟 say 写出 wav
        out = cmd[cmd.index("-o") + 1]
        with open(out, "wb") as f:
            f.write(b"WAVDATA")
        class R:
            returncode = 0
        return R()
    monkeypatch.setattr(tts.subprocess, "run", fake_run)
    assert tts.synthesize("你好呀") == b"WAVDATA"
    assert calls[0][0] == "say" and "你好呀" in calls[0]
