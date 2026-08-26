# 编排:入站消息 -> (STT) -> M0 答题(带会话历史) -> 情绪标签 -> (TTS) -> 出站消息列表。
# 纯编排,依赖的 app.answer / stt / tts 均可被测试 monkeypatch。ctx 持短期会话记忆。
import base64
from scripturelamb import app
from . import protocol, emotion, tts, stt


def _answer_to_messages(text, E, verses, ctx):
    history = ctx.history()                       # 仅上文(不含当前这句)
    memories = ctx.memory.retrieve(text) if ctx.memory else None   # 长期记忆检索
    ans, mode, hits = app.answer(text, E, verses, history=history, memories=memories)
    ctx.add_user(text)                            # 记录本轮
    ctx.add_assistant(ans)
    if ctx.memory:
        ctx.memory.remember_from(text, ans)       # 抽取用户事实入长期记忆
    tag = emotion.derive(mode, text, ans)         # 按用户这句话的内容选情绪
    if tts.available():
        audio = base64.b64encode(tts.synthesize(ans)).decode("ascii")
    else:
        audio = None
    refs = [h[0] for h in hits]
    return [
        protocol.action(tag["emotion"], tag["gesture"], tag["intensity"], tag["duration"]),
        protocol.say(ans, audio, refs),
    ]


def _respond(text, E, verses, ctx):
    return ([protocol.state("thinking")]
            + _answer_to_messages(text, E, verses, ctx)
            + [protocol.state("idle")])


def handle_inbound(msg, E, verses, ctx):
    t = msg.get("type")
    if t == "hello":
        return [protocol.state("idle")]
    if t == "touch":
        return []                       # v1 暂不处理触摸
    if t == "user_text":
        return _respond(msg.get("text", ""), E, verses, ctx)
    if t == "audio":
        pcm = base64.b64decode(msg.get("data", ""))
        text = stt.transcribe(pcm, msg.get("rate", 16000))
        return _respond(text, E, verses, ctx)
    return [protocol.error(f"unknown message type: {t}")]
