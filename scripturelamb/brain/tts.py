# 文字转语音:调用 piper 二进制(缺失则 available()=False),返回 wav 字节。
import os, shutil, subprocess, tempfile

TTS_BIN   = os.environ.get("PIPER_BIN", "piper")
TTS_MODEL = os.environ.get("PIPER_MODEL", "")   # .onnx 声音模型路径


def _which():
    return shutil.which(TTS_BIN)


def available():
    return _which() is not None and bool(TTS_MODEL)


def synthesize(text):
    if _which() is None:
        raise RuntimeError("piper binary not found")
    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
        path = f.name
    try:
        subprocess.run([_which(), "-m", TTS_MODEL, "-f", path],
                       input=text, text=True, capture_output=True, timeout=120)
        with open(path, "rb") as w:
            return w.read()
    finally:
        if os.path.exists(path):
            os.remove(path)
