import io, wave
from scripturelamb.body import sound
from scripturelamb.brain import vocabulary


def _parse(b):
    w = wave.open(io.BytesIO(b))
    return w.getnchannels(), w.getsampwidth(), w.getframerate(), w.getnframes()


def test_every_emotion_has_a_sound():
    # 词表里每个情绪都得有嗓音(和"每情绪有 style"对齐)
    for e in vocabulary.EMOTIONS:
        b = sound.synth(e)
        assert b[:4] == b"RIFF", e
        ch, sw, sr, n = _parse(b)
        assert ch == 1 and sw == 2 and n > 0, e       # 单声道 16bit,非空


def test_states_have_sounds():
    for s in ("attentive", "idle"):
        assert sound.synth(s)[:4] == b"RIFF"


def test_deterministic():
    assert sound.synth("warm") == sound.synth("warm")     # 无随机,可复现


def test_unknown_name_falls_back():
    assert sound.synth("nonexistent")[:4] == b"RIFF"       # 回退 calm,不崩


def test_durations_reasonable():
    for name in sound.names():
        _, _, sr, n = _parse(sound.synth(name))
        dur = n / sr
        assert 0.05 < dur < 2.0, (name, dur)              # 小声音,不冗长
