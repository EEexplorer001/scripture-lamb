# 文字转语音:可切换后端 TTS_BACKEND = edge(高质量神经嗓音,在线) / say(macOS本地) / piper(本地跨平台)。
# edge 失败(离线等)自动回退本地 say。全程 subprocess/库,不引重型音频依赖。返回音频字节。
import asyncio, os, shutil, subprocess, tempfile

TTS_BACKEND = os.environ.get("TTS_BACKEND", "edge")            # edge / say / piper
EDGE_VOICE  = os.environ.get("EDGE_VOICE", "zh-CN-XiaoxiaoNeural")
SAY_VOICE   = os.environ.get("SAY_VOICE", "Tingting")
PIPER_BIN   = os.environ.get("PIPER_BIN", "piper")
PIPER_MODEL = os.environ.get("PIPER_MODEL", "")


def _piper_available():
    return shutil.which(PIPER_BIN) is not None and bool(PIPER_MODEL)


def _say_available():
    return shutil.which("say") is not None


def available():
    # 本地总有兜底(macOS say);edge 视作可达,失败会回退。
    return _piper_available() or _say_available()


def _read_and_cleanup(path):
    try:
        with open(path, "rb") as f:
            return f.read()
    finally:
        if os.path.exists(path):
            os.remove(path)


def _edge(text):
    import edge_tts
    path = tempfile.mktemp(suffix=".mp3")

    async def run():
        await edge_tts.Communicate(text, EDGE_VOICE).save(path)
    asyncio.run(run())                      # 在线程/无循环环境里跑;server 端已 to_thread
    return _read_and_cleanup(path)


def _piper(text):
    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
        path = f.name
    subprocess.run([shutil.which(PIPER_BIN), "-m", PIPER_MODEL, "-f", path],
                   input=text, text=True, capture_output=True, timeout=120)
    return _read_and_cleanup(path)


def _say(text):
    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
        path = f.name
    base = ["say", "-o", path, "--data-format=LEI16@16000"]
    subprocess.run(base + (["-v", SAY_VOICE] if SAY_VOICE else []) + [text],
                   capture_output=True, text=True, timeout=60)
    if not os.path.exists(path) or os.path.getsize(path) == 0:
        subprocess.run(base + [text], capture_output=True, text=True, timeout=60)
    return _read_and_cleanup(path)


def _local(text):
    if _piper_available():
        return _piper(text)
    if _say_available():
        return _say(text)
    raise RuntimeError("no local TTS backend (piper/say)")


def synthesize(text):
    backend = os.environ.get("TTS_BACKEND", TTS_BACKEND)
    if backend == "edge":
        try:
            return _edge(text)              # 高质量;失败(离线)→ 回退本地
        except Exception:
            return _local(text)
    if backend == "piper" and _piper_available():
        return _piper(text)
    return _local(text)
