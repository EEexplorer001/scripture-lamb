# 语音转文字:调用 whisper.cpp 的 whisper-cli(缺失/无模型则 available()=False)。
# 吃 wav 字节(身体端录好的),全程 subprocess,不引 python 音频库。
import os, shutil, subprocess, tempfile

BASE      = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
STT_BIN   = os.environ.get("WHISPER_BIN", "whisper-cli")
STT_MODEL = os.environ.get("WHISPER_MODEL", os.path.join(BASE, "data", "models", "ggml-small.bin"))
STT_LANG  = os.environ.get("WHISPER_LANG", "zh")


def _which():
    return shutil.which(STT_BIN)


def available():
    return _which() is not None and os.path.exists(STT_MODEL)


def transcribe(wav_bytes, rate=16000):
    if _which() is None:
        raise RuntimeError("whisper binary not found")
    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
        f.write(wav_bytes)
        path = f.name
    try:
        subprocess.run([_which(), "-m", STT_MODEL, "-f", path, "-l", STT_LANG,
                        "-nt", "-otxt", "-of", path],
                       capture_output=True, text=True, timeout=120)
        txt_path = path + ".txt"
        if os.path.exists(txt_path):
            with open(txt_path, encoding="utf-8") as t:
                return t.read().strip()
        return ""
    finally:
        for p in (path, path + ".txt"):
            if os.path.exists(p):
                os.remove(p)
