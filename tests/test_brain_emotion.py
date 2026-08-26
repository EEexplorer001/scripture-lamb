import pytest
from scripturelamb.brain import emotion, vocabulary


@pytest.mark.parametrize("mode,expected", [
    ("faith",        {"emotion": "warm",       "gesture": "nod",     "intensity": 0.6,  "duration": 2.0}),
    ("life",         {"emotion": "joyful",     "gesture": "tilt",    "intensity": 0.5,  "duration": 1.5}),
    ("professional", {"emotion": "calm",       "gesture": "none",    "intensity": 0.3,  "duration": 1.0}),
    ("crisis",       {"emotion": "comforting", "gesture": "lean_in", "intensity": 0.85, "duration": 2.5}),
])
def test_derive_by_mode(mode, expected):
    assert emotion.derive(mode, "任意文字") == expected


def test_derive_unknown_mode_uses_default():
    e, g, i, d = vocabulary.DEFAULT
    assert emotion.derive("???", "x") == {
        "emotion": e, "gesture": g, "intensity": i, "duration": d}


def test_derive_output_is_always_valid():
    for mode in ("faith", "life", "professional", "crisis", "???"):
        t = emotion.derive(mode)
        assert vocabulary.is_valid(t["emotion"], t["gesture"])
