# 身体 B0:麦克风采集(VAD 自动断句)+ 扬声器播放。可插拔后端(Mac sox/afplay)。
# 命令构造是纯函数(可测);真录音/播放是 async I/O(靠真麦验证)。返回/接收 16k 单声道 WAV 字节。
import asyncio, os, shutil, subprocess, tempfile

REC_BIN  = os.environ.get("REC_BIN", "sox")       # 采集后端:Mac=sox → Pi=arecord
PLAY_BIN = os.environ.get("PLAY_BIN", "afplay")   # 播放后端:Mac=afplay → Pi=aplay
RATE     = int(os.environ.get("REC_RATE", "16000"))
# VAD 灵敏度:起始阈值(说话多响算开始,调钝防静音误触发)/ 断句静默秒数(停多久算说完)。
VAD_START = os.environ.get("VAD_START", "4%")
VAD_STOP_S = os.environ.get("VAD_STOP_S", "1.0")
VAD_STOP = os.environ.get("VAD_STOP", "3%")
# 最小有效话长(字节):短于此视作杂音/误触发,丢弃不上传(配合大脑侧 whisper 幻觉过滤)。
MIN_UTTER_BYTES = int(os.environ.get("MIN_UTTER_BYTES", "12000"))   # ~0.35s @16k/mono/16bit


def available():
    return shutil.which(REC_BIN) is not None


def record_cmd(path, rate=RATE):
    # sox 从默认输入设备录,silence 效果做 VAD:
    #   起录 = 检测到 0.1s 高于 VAD_START 的声音(并裁掉前导静默)
    #   断句 = 之后出现 VAD_STOP_S 秒低于 VAD_STOP 的静默
    return [REC_BIN, "-d", "-r", str(rate), "-c", "1", "-b", "16", path,
            "silence", "1", "0.1", VAD_START, "1", VAD_STOP_S, VAD_STOP]


def play_cmd(path):
    return [PLAY_BIN, path]


async def record_utterance(on_start=None, max_s=15.0, rate=RATE, abort=None):
    # 录一段话:阻塞到 VAD 断句(或 max_s 看门狗)。检测到起始时回调 on_start(发 listening + 本地反射)。
    # abort():录制中返回真 → 立即中止并返回 None(半双工:机器人一开口/放音就停止采集,防自听)。
    # 返回 WAV 字节;太短(没真说话)或被中止 → None。
    path = tempfile.mktemp(suffix=".wav")
    proc = await asyncio.create_subprocess_exec(
        *record_cmd(path, rate), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    aborted = {"v": False}

    async def watch_onset():
        # sox 起录后才往文件写样本(前导静默被裁)→ 文件涨过阈值即"人声起始"。
        while True:
            await asyncio.sleep(0.05)
            try:
                if os.path.getsize(path) > 2000:      # 44B 头 + ~60ms 音频
                    if on_start:
                        await on_start()              # 起始回调是 async(发 listening + 本地反射)
                    return
            except OSError:
                pass

    async def watch_abort():
        while abort:
            await asyncio.sleep(0.05)
            if abort():
                aborted["v"] = True
                proc.kill()
                return

    onset = asyncio.create_task(watch_onset())
    aborter = asyncio.create_task(watch_abort()) if abort else None
    try:
        await asyncio.wait_for(proc.wait(), timeout=max_s)
    except asyncio.TimeoutError:
        proc.kill()
        await proc.wait()
    onset.cancel()
    if aborter:
        aborter.cancel()
    try:
        data = open(path, "rb").read() if os.path.exists(path) else b""
    finally:
        if os.path.exists(path):
            os.remove(path)
    if aborted["v"]:
        return None                                   # 被自身放音中止 → 不当输入
    return data if len(data) > MIN_UTTER_BYTES else None   # 太短(杂音/误触)→ 丢弃


async def play(wav_bytes, abort=None):
    # 播一段音频,阻塞到放完(供半双工:调用方在前后 mute/unmute)。afplay 按内容嗅探,mp3/wav 皆可。
    # abort():播放中返回真 → 立即掐断(用于"音频输出关"能打断正在说的话)。
    if not wav_bytes:
        return
    path = tempfile.mktemp(suffix=".wav")
    open(path, "wb").write(wav_bytes)
    try:
        proc = await asyncio.create_subprocess_exec(
            *play_cmd(path), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        if abort is None:
            await proc.wait()
        else:
            while proc.returncode is None:
                if abort():
                    proc.kill()
                    break
                try:
                    await asyncio.wait_for(proc.wait(), 0.1)
                except asyncio.TimeoutError:
                    pass
    finally:
        if os.path.exists(path):
            os.remove(path)
