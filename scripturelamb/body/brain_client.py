# 身体 B3/B-cog 接缝:主脑可达用远程(WiFi),否则降级本地脑。
# Failover 纯逻辑(可测);LocalBrainAdapter 依赖全注入(STT/TTS/播放/显示)→ body 包不 import brain。
import asyncio


class Failover:
    # 在线/离线切换,只在【状态跳变】时打点(不是每次调用都喊)。默认在线(先假设可达)。
    def __init__(self, on_switch=None):
        self.online = True
        self.on_switch = on_switch

    def mark_down(self):
        if self.online:                 # 在线 → 离线
            self.online = False
            if self.on_switch:
                self.on_switch(False)

    def mark_up(self):
        if not self.online:             # 离线 → 在线
            self.online = True
            if self.on_switch:
                self.on_switch(True)


class LocalBrainAdapter:
    # 降级模式:本地 STT → 降级脑 reflex → 本地 TTS 出声。依赖注入,便于测试且不耦合 brain 包。
    def __init__(self, reflex, *, transcribe=None, synthesize=None, play=None, emit=None):
        self.reflex = reflex            # LocalReflexBrain
        self.transcribe = transcribe    # wav_bytes -> text(本地 whisper;缺则空)
        self.synthesize = synthesize    # text -> audio bytes(本地 say;缺则不出声)
        self.play = play                # async: audio bytes -> 播放
        self.emit = emit                # (role, text, refs) -> 显示;role: heard/local

    async def on_text(self, text):
        await self._respond(text)

    async def on_audio(self, wav):
        text = self.transcribe(wav) if self.transcribe else ""
        if self.emit:
            self.emit("heard", text, [])         # 先回显识别到的话
        await self._respond(text)

    async def _respond(self, text):
        r = self.reflex.respond(text)
        if self.emit:
            self.emit("local", r["text"], r["refs"])
        if self.synthesize and self.play:
            audio = self.synthesize(r["text"])
            if audio:
                await self.play(audio)
