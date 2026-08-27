# 编排:入站消息 -> (STT) -> M0 答题(带会话历史) -> 情绪标签 -> (TTS) -> 出站消息列表。
# 纯编排,依赖的 app.answer / stt / tts 均可被测试 monkeypatch。ctx 持短期会话记忆。
import base64
from scripturelamb import app
from . import protocol, emotion, tts, stt, vocabulary, timectx, initiative, world, normalize, gesture


def _world_ctx():
    # 世界上下文 = 时间 +(开了 WORLD_SENSE 才有的)真实天气。关着则只有时间,不谈天气。
    t = timectx.now_context()
    w = world.now_weather()
    return f"{t};天气:{w}" if w else t


def _answer_to_messages(text, E, verses, ctx):
    history = ctx.history()                       # 仅上文(不含当前这句)
    memories = ctx.memory.retrieve(text) if ctx.memory else None   # 长期记忆检索
    ans, mode, hits = app.answer(text, E, verses, history=history, memories=memories,
                                 time_ctx=_world_ctx())
    ctx.add_user(text)                            # 记录本轮
    ctx.add_assistant(ans)
    if ctx.memory:
        ctx.memory.remember_from(text, ans)       # 抽取用户事实入长期记忆
    tag = emotion.derive(mode, text, ans)         # 按用户这句话的内容选情绪
    refs = [h[0] for h in hits]
    g = gesture.decide(tag["emotion"])            # 独立策略:多数时候 none(不机械点头)
    return [
        protocol.action(tag["emotion"], g, tag["intensity"], tag["duration"]),
        protocol.say(ans, tts_audio(ans), refs),
    ]


def tts_audio(text):
    # 合成语音(base64 wav);无 TTS 后端则 None。回复/问候/主动都用它,才有声。
    return base64.b64encode(tts.synthesize(text)).decode("ascii") if tts.available() else None


def _respond(text, E, verses, ctx):
    return ([protocol.state("thinking")]
            + _answer_to_messages(text, E, verses, ctx)
            + [protocol.state("idle")])


def _greeting_messages(ctx):
    # 连上即主动打招呼。若关了主动说话 → 只做动作(不说话),尊重开关。
    g, i, d = vocabulary.style("warm")
    if not getattr(ctx, "allow_speech", True):
        return [protocol.action("warm", g, i, d, origin="proactive"),
                protocol.state("idle")]
    text = initiative.greeting(ctx.memory.recent(), _world_ctx())
    return [protocol.state("thinking"),
            protocol.action("warm", g, i, d, origin="proactive"),
            protocol.say(text, tts_audio(text), [], origin="proactive"),
            protocol.state("idle")]


def handle_inbound(msg, E, verses, ctx):
    t = msg.get("type")
    if t == "hello":
        if ctx.memory and ctx.memory.facts:       # 认识对方 → 主动问候
            return _greeting_messages(ctx)
        return [protocol.state("idle")]
    if t == "touch":
        return []                       # v1 暂不处理触摸
    if t == "user_text":
        return _respond(normalize.to_simplified(msg.get("text", "")), E, verses, ctx)
    if t == "audio":
        pcm = base64.b64decode(msg.get("data", ""))
        text = normalize.to_simplified(stt.transcribe(pcm, msg.get("rate", 16000)))
        return [protocol.heard(text)] + _respond(text, E, verses, ctx)   # 回显识别文字
    return [protocol.error(f"unknown message type: {t}")]
