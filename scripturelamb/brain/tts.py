# 文字转语音:优先 piper(跨平台/树莓派),否则回退 macOS 自带 `say`(零安装)。返回 wav 字节。
# 全程 subprocess 调 CLI,不引任何 Python 音频库(避开 py3.14 兼容风险)。
import os, shutil, subprocess, tempfile

TTS_BIN   = os.environ.get("PIPER_BIN", "piper")
TTS_MODEL = os.environ.get("PIPER_MODEL", "")   # piper .onnx 声音模型
SAY_VOICE = os.environ.get("SAY_VOICE", "Tingting")   # macOS 中文声(缺失则回退默认声)


def _piper_available():
    return shutil.which(TTS_BIN) is not None and bool(TTS_MODEL)


def _say_available():
    return shutil.which("say") is not None


def available():
    return _piper_available() or _say_available()


def _read_and_cleanup(path):
    try:
        with open(path, "rb") as f:
            return f.read()
    finally:
        if os.path.exists(path):
            os.remove(path)


def _piper(text):
    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
        path = f.name
    subprocess.run([shutil.which(TTS_BIN), "-m", TTS_MODEL, "-f", path],
                   input=text, text=True, capture_output=True, timeout=120)
    return _read_and_cleanup(path)


def _say(text):
    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
        path = f.name
    base = ["say", "-o", path, "--data-format=LEI16@16000"]
    subprocess.run(base + (["-v", SAY_VOICE] if SAY_VOICE else []) + [text],
                   capture_output=True, text=True, timeout=60)
    if not os.path.exists(path) or os.path.getsize(path) == 0:   # 声音无效等 → 退回默认声
        subprocess.run(base + [text], capture_output=True, text=True, timeout=60)
    return _read_and_cleanup(path)


def synthesize(text):
    if _piper_available():
        return _piper(text)
    if _say_available():
        return _say(text)
    raise RuntimeError("no TTS backend available (piper/say)")
