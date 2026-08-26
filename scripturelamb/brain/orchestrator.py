# 编排:入站消息 -> (STT) -> M0 答题 -> 情绪标签 -> (TTS) -> 出站消息列表。
# 纯编排,依赖的 app.answer / stt / tts 均可被测试 monkeypatch。
import base64
from scripturelamb import app
from . import protocol, emotion, tts, stt


def _answer_to_messages(text, E, verses):
    ans, mode, hits = app.answer(text, E, verses)
    tag = emotion.derive(mode, ans)
    if tts.available():
        audio = base64.b64encode(tts.synthesize(ans)).decode("ascii")
    else:
        audio = None
    refs = [h[0] for h in hits]
    return [
        protocol.action(tag["emotion"], tag["gesture"],
                        tag["intensity"], tag["duration"]),
        protocol.say(ans, audio, refs),
    ]


def handle_inbound(msg, E, verses):
    t = msg.get("type")
    if t == "hello":
        return [protocol.state("idle")]
    if t == "touch":
        return []                       # v1 暂不处理触摸
    if t == "user_text":
        return ([protocol.state("thinking")]
                + _answer_to_messages(msg.get("text", ""), E, verses)
                + [protocol.state("idle")])
    if t == "audio":
        pcm = base64.b64decode(msg.get("data", ""))
        text = stt.transcribe(pcm, msg.get("rate", 16000))
        return ([protocol.state("thinking")]
                + _answer_to_messages(text, E, verses)
                + [protocol.state("idle")])
    return [protocol.error(f"unknown message type: {t}")]
