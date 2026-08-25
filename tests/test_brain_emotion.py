import pytest
from scripturelamb.brain import emotion


@pytest.mark.parametrize("mode,expected", [
    ("faith", {"emotion": "warm", "gesture": "nod"}),
    ("life", {"emotion": "cheerful", "gesture": "tilt"}),
    ("professional", {"emotion": "neutral", "gesture": "none"}),
    ("crisis", {"emotion": "concerned", "gesture": "lean_in"}),
])
def test_derive_by_mode(mode, expected):
    assert emotion.derive(mode, "任意文字") == expected


def test_derive_unknown_mode_defaults_neutral():
    assert emotion.derive("???", "x") == {"emotion": "neutral", "gesture": "none"}
