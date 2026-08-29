# 身体 B3:免提倾听循环 + 半双工。逻辑可注入(record/send/halfduplex)→ 可单测,不碰真麦。
# 半双工:机器人说话(放 say.audio)期间静音麦克风,防它听到自己(回声自触发)。
import asyncio


class HalfDuplex:
    # 半双工闸门:播放期间 muted=True,倾听循环暂停采集。纯状态,零 I/O。
    def __init__(self):
        self._muted = False

    @property
    def muted(self):
        return self._muted

    def mute(self):
        self._muted = True      # 开始播放

    def unmute(self):
        self._muted = False     # 播放结束


async def listen_loop(*, record, send_listening, send_audio, halfduplex,
                      on_start=None, on_discard=None, running=None, idle_sleep=0.05):
    """免提续听主循环。参数全可注入,便于测试:
    - record(on_start) -> (async) WAV 字节或 None:录一段话(内部 VAD 断句)。
    - send_listening() -> (async):检测到人声起始时发(上行 listening 信号)。
    - send_audio(wav) -> (async):断句后把整段话上行。
    - halfduplex:HalfDuplex,muted 时不采集(机器人正在说)。
    - on_start():本地反射(如"👂在听"),与 send_listening 一起在起始触发。
    - running():返回 False 即停。
    保证:muted 时不录;录完发现已进入播放 → 丢弃该段(防自听)。
    """
    running = running or (lambda: True)
    while running():
        if halfduplex.muted:
            await asyncio.sleep(idle_sleep)     # 播放中,不采集
            continue

        fired = {"done": False}

        async def _onset():
            if fired["done"]:
                return
            fired["done"] = True
            if on_start:
                on_start()                 # 本地反射(同步、快:如"👂在听")
            await send_listening()          # 起始即发 listening,不等整段录完

        wav = await record(on_start=_onset)
        if halfduplex.muted or not wav:         # 录制期间进入播放,或没真说话 → 丢弃
            if fired["done"] and on_discard:    # 起始发过 listening 却没成句 → 清 listening,别卡住
                await on_discard()
            continue
        await send_audio(wav)
