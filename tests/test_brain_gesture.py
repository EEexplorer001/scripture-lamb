import random
from scripturelamb.brain import gesture, vocabulary


class _Roll:
    def __init__(self, v):
        self.v = v

    def random(self):
        return self.v


def test_gestures_when_roll_below_prob():
    # comforting 概率 0.7,掷 0.0 → 一定动,且用该情绪的动作
    assert gesture.decide("comforting", _Roll(0.0)) == vocabulary.style("comforting")[0]


def test_none_when_roll_high():
    assert gesture.decide("comforting", _Roll(0.99)) == "none"


def test_calm_mostly_still():
    # calm 概率仅 0.15,掷 0.5 → 不动
    assert gesture.decide("calm", _Roll(0.5)) == "none"


def test_output_valid():
    for e in vocabulary.EMOTIONS:
        g = gesture.decide(e, random.Random(1))
        assert g == "none" or g in vocabulary.GESTURES


def test_mostly_none_over_many_draws():
    rng = random.Random(3)
    gs = [gesture.decide("warm", rng) for _ in range(1000)]
    assert gs.count("none") > 500          # warm 概率 0.35 → 多数不动
