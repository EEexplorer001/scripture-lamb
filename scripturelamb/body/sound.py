# 身体 B1/B2:小羊自己的非语言小声音(程序合成,零素材、全本地)。读 vocabulary 情绪名 → WAV 字节。
# 可爱的关键:滑音(portamento)+ 轻 FM(嗓音感)+ 颤音(活气)+ 软 ADSR(去咔)+ 中高音区/协和短句。
# 确定性(无随机)→ 可测、可复现。身体渲染层,大脑不参与(它只发语义情绪名)。
import io, wave
import numpy as np

SR = 22050


def _adsr(n, attack=0.02, release=0.09):
    env = np.ones(n)
    a = min(int(attack * SR), n // 2)               # 短音也不溢出
    r = min(int(release * SR), n - a)
    if a:
        env[:a] = np.linspace(0, 1, a) ** 1.5
    if r:
        env[-r:] = np.linspace(1, 0, r) ** 1.8
    return env


def _tone(f0, f1=None, dur=0.16, *, fm_ratio=2.0, fm_index=0.35,
          vib_hz=6.0, vib_depth=0.015, vol=1.0):
    # 一个音:f0→f1 指数滑音,叠 FM + 颤音 + 软包络 + 一点二次谐波(暖而不刺)。
    f1 = f0 if f1 is None else f1
    n = int(dur * SR)
    t = np.arange(n) / SR
    f = f0 * (f1 / f0) ** (t / dur)
    f = f * (1 + vib_depth * np.sin(2 * np.pi * vib_hz * t))
    ph = 2 * np.pi * np.cumsum(f) / SR
    ph = ph + fm_index * np.sin(fm_ratio * ph)
    sig = np.sin(ph) + 0.12 * np.sin(2 * ph)
    return sig * _adsr(n) * vol


def _seq(*parts, gap=0.03):
    g = np.zeros(int(gap * SR))
    out = []
    for p in parts:
        out.append(p); out.append(g)
    return np.concatenate(out)


def _to_wav(sig):
    sig = np.clip(sig, -1, 1)
    pcm = (sig * 0.55 * 32767).astype("<i2")        # 0.55 柔和音量
    buf = io.BytesIO()
    w = wave.open(buf, "wb")
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes(pcm.tobytes()); w.close()
    return buf.getvalue()


# 情绪/状态 → 声音轮廓(音高约:C5≈523 E5≈659 G5≈784 A5≈880 C6≈1047)
_BUILD = {
    "warm":       lambda: _seq(_tone(560, 500, 0.14), _tone(470, 440, 0.20, vol=0.9)),
    "curious":    lambda: _tone(520, 830, 0.20, fm_index=0.45, vib_depth=0.02),
    "playful":    lambda: _seq(_tone(620, 660, 0.09), _tone(740, 780, 0.09),
                               _tone(900, 940, 0.12)),
    "joyful":     lambda: _seq(_tone(523, 523, 0.08), _tone(659, 659, 0.08),
                               _tone(784, 784, 0.08), _tone(1047, 1047, 0.14)),
    "comforting": lambda: _tone(480, 400, 0.42, fm_index=0.25, vib_hz=5, vol=0.9),
    "reverent":   lambda: _tone(430, 400, 0.50, fm_index=0.20, vib_hz=4.5, vol=0.85),
    "thoughtful": lambda: _seq(_tone(560, 545, 0.16, vol=0.8),
                               _tone(540, 560, 0.18, vol=0.8)),
    "concerned":  lambda: _seq(_tone(560, 520, 0.14, vol=0.85),
                               _tone(500, 470, 0.20, vol=0.85)),
    "calm":       lambda: _tone(500, 490, 0.34, fm_index=0.20, vib_hz=4,
                                vib_depth=0.01, vol=0.8),
    # 状态音
    "attentive":  lambda: _tone(600, 720, 0.10, fm_index=0.4, vol=0.8),   # 倾听"唔?"
    "idle":       lambda: _tone(700, 660, 0.10, fm_index=0.3, vol=0.5),   # idle 极轻小叮
}


def names():
    return list(_BUILD)


def synth(name):
    # 情绪/状态名 → WAV 字节。未知名回退 calm(与 vocabulary.style 的兜底一致)。
    build = _BUILD.get(name, _BUILD["calm"])
    return _to_wav(build())
