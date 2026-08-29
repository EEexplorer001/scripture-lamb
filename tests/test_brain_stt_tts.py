from scripturelamb.brain import stt, tts


def test_tts_available_true_if_piper_or_say(monkeypatch):
    monkeypatch.setattr(tts, "_piper_available", lambda: False)
    monkeypatch.setattr(tts, "_say_available", lambda: True)
    assert tts.available() is True                       # 有 say 就行(macOS)
    monkeypatch.setattr(tts, "_say_available", lambda: False)
    assert tts.available() is False                      # 两个后端都没有


def test_stt_hallucination_filter():
    # whisper 对静音/杂音的字幕类幻觉要判掉(修"凭空冒 字幕制作:贝尔")
    assert stt._is_hallucination("字幕制作:贝尔") is True
    assert stt._is_hallucination("谢谢观看,请订阅") is True
    assert stt._is_hallucination("") is True
    assert stt._is_hallucination("愿主赐福给你平安") is False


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
    monkeypatch.setenv("TTS_BACKEND", "say")          # 锁定本地后端,别走 edge/网络
    monkeypatch.setattr(tts, "_piper_available", lambda: False)
    monkeypatch.setattr(tts, "_say_available", lambda: False)
    try:
        tts.synthesize("你好")
        assert False, "should have raised"
    except RuntimeError:
        pass


def test_tts_edge_backend_used(monkeypatch):
    # 默认后端 edge:直接用神经嗓音(打桩 _edge,不真联网)
    monkeypatch.setenv("TTS_BACKEND", "edge")
    monkeypatch.setenv("VOICE_PITCH", "0")            # 隔离升调,只验后端选择
    monkeypatch.setattr(tts, "_edge", lambda text: b"MP3DATA")
    assert tts.synthesize("你好") == b"MP3DATA"


def test_tts_edge_falls_back_to_local_on_error(monkeypatch):
    # edge 挂了(离线等)→ 自动回退本地 say,绝不哑火
    monkeypatch.setenv("TTS_BACKEND", "edge")
    monkeypatch.setenv("VOICE_PITCH", "0")

    def boom(text):
        raise RuntimeError("offline")
    monkeypatch.setattr(tts, "_edge", boom)
    monkeypatch.setattr(tts, "_piper_available", lambda: False)
    monkeypatch.setattr(tts, "_say_available", lambda: True)
    monkeypatch.setattr(tts, "_say", lambda text: b"WAVFALLBACK")
    assert tts.synthesize("你好") == b"WAVFALLBACK"


def test_tts_say_backend_builds_command(monkeypatch):
    # 无 piper 时走 say:构造 say 命令、返回文件字节(不真调系统,打桩 subprocess)
    monkeypatch.setenv("TTS_BACKEND", "say")
    monkeypatch.setenv("VOICE_PITCH", "0")            # 隔离升调,只验命令构造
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


# ---- 升调(声音身份:说话变可爱)----

def test_pitch_disabled_returns_input(monkeypatch):
    monkeypatch.setenv("VOICE_PITCH", "0")
    assert tts._pitch(b"RIFFsomewavdata") == b"RIFFsomewavdata"   # 关 → 原样


def test_pitch_no_sox_returns_input(monkeypatch):
    monkeypatch.setenv("VOICE_PITCH", "320")
    monkeypatch.setattr(tts.shutil, "which", lambda _: None)      # 无 sox
    assert tts._pitch(b"RIFFsomewavdata") == b"RIFFsomewavdata"   # 无工具 → 原样,不搞没


def test_pitch_shifts_real_wav(monkeypatch):
    # 集成:真 sox 对真 WAV 升调 → 仍是合法 WAV 且字节确实变了
    import shutil as _sh
    if _sh.which("sox") is None:
        import pytest
        pytest.skip("no sox")
    from scripturelamb.body import sound          # 借合成器造一段真 WAV
    wav = sound.synth("warm")
    monkeypatch.setenv("VOICE_PITCH", "320")
    out = tts._pitch(wav)
    assert out[:4] == b"RIFF" and out != wav                     # 升调后仍合法,且变了
