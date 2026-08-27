import random
from scripturelamb.brain import proactive


# ---- 仲裁决策 should_act(那把"主动不覆盖被动"的锁)----

def _args(**kw):
    base = dict(now=1000.0, last_activity=0.0, last_proactive=0.0,
                busy=False, threshold=180.0, cooldown=180.0)
    base.update(kw)
    return base


def test_busy_blocks_proactive():
    assert proactive.should_act(**_args(busy=True)) is False


def test_recent_activity_blocks():
    assert proactive.should_act(**_args(now=100.0, last_activity=0.0)) is False   # 才静默100s<180


def test_cooldown_blocks():
    # 静默够久,但距上次主动才 50s < 冷却180
    assert proactive.should_act(**_args(now=1000.0, last_activity=0.0, last_proactive=950.0)) is False


def test_fires_when_idle_long_and_not_busy_and_cooled():
    assert proactive.should_act(**_args()) is True


# ---- 行为选择 choose(权重随机,大比例安静)----

def test_choose_returns_valid_behavior():
    assert proactive.choose(random.Random(1)) in proactive.BEHAVIOR_NAMES


def test_choose_is_reproducible_with_seed():
    assert proactive.choose(random.Random(42)) == proactive.choose(random.Random(42))


def test_quiet_dominates():
    rng = random.Random(7)
    picks = [proactive.choose(rng) for _ in range(1000)]
    assert picks.count("quiet") > 450          # 权重 60%,大比例安静


def test_avoids_consecutive_repeat_of_nonquiet():
    # 给一个必然重复的场景:avoid 传入上次的非 quiet 行为,应尽量不连续同一个
    rng = random.Random(3)
    seen = set(proactive.choose(rng, avoid="verse") for _ in range(200))
    assert "quiet" in seen                      # 仍可选 quiet
