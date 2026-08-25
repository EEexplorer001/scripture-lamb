# 语音转文字:调用 whisper.cpp 二进制(缺失则 available()=False)。
import os, shutil, subprocess, tempfile, wave

STT_BIN   = os.environ.get("WHISPER_BIN", "whisper-cli")
STT_MODEL = os.environ.get("WHISPER_MODEL", "")   # ggml 模型路径


def _which():
    return shutil.which(STT_BIN)


def available():
    return _which() is not None and bool(STT_MODEL)


def transcribe(pcm_bytes, rate=16000):
    if _which() is None:
        raise RuntimeError("whisper binary not found")
    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
        path = f.name
    try:
        with wave.open(path, "wb") as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(rate)
            w.writeframes(pcm_bytes)
        out = subprocess.run(
            [_which(), "-m", STT_MODEL, "-f", path, "-nt", "-otxt", "-of", path],
            capture_output=True, text=True, timeout=120)
        txt_path = path + ".txt"
        if os.path.exists(txt_path):
            with open(txt_path, encoding="utf-8") as t:
                return t.read().strip()
        return out.stdout.strip()
    finally:
        for p in (path, path + ".txt"):
            if os.path.exists(p):
                os.remove(p)
