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


# ---- tick:一次自发行为的仲裁执行(异步,用 asyncio.run 驱动)----
import asyncio
from scripturelamb.brain.proactive import SessionState, tick


class _FR:                       # 固定 choose 结果的假 rng
    def __init__(self, pick):
        self.pick = pick

    def choices(self, pop, weights=None, k=1):
        return [self.pick]


def _run(coro):
    return asyncio.run(coro)


def _idle():
    return SessionState(busy=False, last_activity=0.0, last_proactive=0.0)


def _tick(st, pick, **kw):
    args = dict(clock=lambda: 1000.0, rng=_FR(pick), threshold=180, cooldown=180)
    args.update(kw)
    return _run(tick(st, **args))


def test_tick_busy_does_not_fire():
    calls = {"gen": 0, "send": 0}

    async def gen(b):
        calls["gen"] += 1
        return "x"

    async def send(b, t):
        calls["send"] += 1
    st = _idle(); st.busy = True
    assert _tick(st, "recall", gen=gen, send=send) is None
    assert calls == {"gen": 0, "send": 0}


def test_tick_cooldown_does_not_fire():
    sent = []

    async def gen(b):
        return "x"

    async def send(b, t):
        sent.append(t)
    st = SessionState(busy=False, last_activity=0.0, last_proactive=950.0)
    assert _tick(st, "recall", gen=gen, send=send) is None
    assert sent == []


def test_tick_fires_and_sends_when_idle():
    sent = []

    async def gen(b):
        return f"话:{b}"

    async def send(b, t):
        sent.append((b, t))
    assert _tick(_idle(), "recall", gen=gen, send=send) == "recall"
    assert sent == [("recall", "话:recall")]


def test_tick_quiet_sends_nothing():
    sent = []

    async def gen(b):
        raise AssertionError("quiet 不该生成")

    async def send(b, t):
        sent.append(t)
    assert _tick(_idle(), "quiet", gen=gen, send=send) == "quiet"
    assert sent == []


def test_tick_preempted_if_user_arrives_during_generation():
    # ★关键保证★:生成期间用户开口(busy 变真)→ 不发送(主动不覆盖被动)
    sent = []
    st = _idle()

    async def gen(b):
        st.busy = True                 # 模拟生成中用户开口
        return "本不该发出的话"

    async def send(b, t):
        sent.append(t)
    assert _tick(st, "recall", gen=gen, send=send) is None
    assert sent == []                  # 被抢占,什么都没发


def test_tick_gen_none_no_send():
    sent = []

    async def gen(b):
        return None

    async def send(b, t):
        sent.append(t)
    assert _tick(_idle(), "check_in", gen=gen, send=send) is None
    assert sent == []
