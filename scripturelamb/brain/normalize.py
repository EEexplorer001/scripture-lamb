# 输入归一化:繁体转简体(opencc,缺失则原样返回,不硬依赖)。
# 语音(whisper)常出繁体,转简后才匹配简体书名 / 走通检索。
try:
    import opencc as _oc
    _T2S = _oc.OpenCC("t2s")
except Exception:
    _T2S = None


def to_simplified(text):
    if not text or _T2S is None:
        return text
    try:
        return _T2S.convert(text)
    except Exception:
        return text
