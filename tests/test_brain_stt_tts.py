from scripturelamb.brain import stt, tts


def test_tts_available_reflects_binary(monkeypatch):
    monkeypatch.setattr(tts, "_which", lambda: "/usr/local/bin/piper")
    monkeypatch.setattr(tts, "TTS_MODEL", "/some/model.onnx")
    assert tts.available() is True
    monkeypatch.setattr(tts, "_which", lambda: None)
    assert tts.available() is False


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


def test_tts_synthesize_raises_when_unavailable(monkeypatch):
    monkeypatch.setattr(tts, "_which", lambda: None)
    try:
        tts.synthesize("你好")
        assert False, "should have raised"
    except RuntimeError:
        pass
