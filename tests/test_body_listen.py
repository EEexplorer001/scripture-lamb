import asyncio
from scripturelamb.body.listen import HalfDuplex, listen_loop


def _run(coro):
    return asyncio.run(coro)


def _runner(n):
    # running() 前 n 次返回真,之后假 —— 让 loop 只转 n 轮
    box = {"i": 0}

    def running():
        box["i"] += 1
        return box["i"] <= n
    return running


def test_halfduplex_toggle():
    h = HalfDuplex()
    assert h.muted is False
    h.mute()
    assert h.muted is True
    h.unmute()
    assert h.muted is False


def test_utterance_sends_listening_at_onset_then_audio():
    events = []

    async def record(on_start=None):
        await on_start()                       # 模拟 VAD 检测到人声起始
        return b"WAVDATA"

    async def send_listening():
        events.append("listening")

    async def send_audio(wav):
        events.append(("audio", wav))

    _run(listen_loop(record=record, send_listening=send_listening,
                     send_audio=send_audio, halfduplex=HalfDuplex(), running=_runner(1)))
    # listening 必须在 audio 之前(起始即发,不等整段录完)
    assert events == ["listening", ("audio", b"WAVDATA")]


def test_local_reflex_fires_on_start():
    reflex = []

    async def record(on_start=None):
        await on_start()
        return b"W"

    async def send_listening():
        pass

    async def send_audio(wav):
        pass

    _run(listen_loop(record=record, send_listening=send_listening, send_audio=send_audio,
                     halfduplex=HalfDuplex(), on_start=lambda: reflex.append("👂"),
                     running=_runner(1)))
    assert reflex == ["👂"]                     # 本地专注反射被触发


def test_no_speech_sends_no_audio():
    sent = []

    async def record(on_start=None):
        return None                            # VAD 没抓到真说话

    async def send_listening():
        sent.append("listening")

    async def send_audio(wav):
        sent.append("audio")

    _run(listen_loop(record=record, send_listening=send_listening, send_audio=send_audio,
                     halfduplex=HalfDuplex(), running=_runner(1)))
    assert "audio" not in sent


def test_onset_without_utterance_calls_discard():
    # 起始发了 listening 却没成句(太短/被打断)→ on_discard 清 listening,别卡死(#6)
    events = []

    async def record(on_start=None):
        await on_start()                       # 触发起始(发 listening)
        return None                            # 但没成句

    async def send_listening():
        events.append("listening")

    async def send_audio(wav):
        events.append("audio")

    async def discard():
        events.append("discard")
    _run(listen_loop(record=record, send_listening=send_listening, send_audio=send_audio,
                     halfduplex=HalfDuplex(), on_discard=discard, running=_runner(1)))
    assert events == ["listening", "discard"]


def test_muted_skips_capture():
    # 半双工:muted(机器人正在说)时根本不采集
    recorded = []

    async def record(on_start=None):
        recorded.append(1)
        return b"W"

    async def send_listening():
        pass

    async def send_audio(wav):
        pass

    h = HalfDuplex()
    h.mute()
    _run(listen_loop(record=record, send_listening=send_listening, send_audio=send_audio,
                     halfduplex=h, running=_runner(3)))
    assert recorded == []                      # 静音期一次都没录


def test_playback_during_record_discards_utterance():
    # 录制期间进入播放(收到主动 say)→ 丢弃该段,防把机器人自己的声音当输入
    sent = []
    h = HalfDuplex()

    async def record(on_start=None):
        h.mute()                               # 录到一半开始播放
        return b"ROBOT_OWN_VOICE"

    async def send_listening():
        pass

    async def send_audio(wav):
        sent.append(wav)

    _run(listen_loop(record=record, send_listening=send_listening, send_audio=send_audio,
                     halfduplex=h, running=_runner(1)))
    assert sent == []                          # 自听被丢弃
