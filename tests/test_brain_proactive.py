import asyncio
import random
from scripturelamb.brain import proactive
from scripturelamb.brain.proactive import SessionState, tick


# ---- should_act(那把"主动不覆盖被动"的锁)----

def _args(**kw):
    base = dict(now=1000.0, last_activity=0.0, last_proactive=0.0,
                busy=False, threshold=180.0, cooldown=180.0)
    base.update(kw)
    return base


def test_busy_blocks():
    assert proactive.should_act(**_args(busy=True)) is False


def test_recent_activity_blocks():
    assert proactive.should_act(**_args(now=100.0)) is False


def test_cooldown_blocks():
    assert proactive.should_act(**_args(last_proactive=950.0)) is False


def test_fires_when_idle_cooled_notbusy():
    assert proactive.should_act(**_args()) is True


# ---- tiers ----

def test_scale_interval_activity():
    # 活跃度→间隔:0=原值(慢),1≈floor(几秒,近乎不停);中间递减
    assert proactive.scale_interval(180, 0.0) == 180
    assert proactive.scale_interval(180, 1.0) == 2.0
    assert proactive.scale_interval(180, 1.0, floor=1.0) == 1.0
    assert 1 < proactive.scale_interval(180, 0.5) < 180


def test_tiers():
    assert proactive.tier("quiet") == "quiet"
    assert proactive.tier("look_around") == "gesture"
    assert proactive.tier("check_in") == "speak"
    assert all(proactive.tier(n) == "sound" for n in proactive._SOUND)   # 声音是独立档,不再绑在动作上


def test_sound_semantic_valid():
    from scripturelamb.brain import vocabulary
    for n in proactive._SOUND:
        assert proactive.sound_semantic(n) in vocabulary.EMOTIONS


def test_sound_and_gesture_are_independent_tiers():
    # 主动能"只出声不动作",也能"只动作不出声"——两者各自独立触发(解耦)
    rng = random.Random(11)
    picks = [proactive.choose(rng, activity=1.0) for _ in range(2000)]
    assert any(proactive.tier(p) == "sound" for p in picks)
    assert any(proactive.tier(p) == "gesture" for p in picks)


def test_gesture_semantic_valid():
    from scripturelamb.brain import vocabulary
    for g in ("look_around", "nod_along", "perk_up"):
        emo, ges = proactive.gesture_semantic(g)
        assert vocabulary.is_valid(emo, ges)


# ---- choose:活跃度 + 说话开关 ----

def test_choose_valid():
    assert proactive.choose(random.Random(1)) in proactive.BEHAVIOR_NAMES


def test_low_activity_mostly_quiet():
    rng = random.Random(7)
    picks = [proactive.choose(rng, activity=0.0) for _ in range(1000)]
    assert picks.count("quiet") > 700          # activity=0 → ~85% 发呆


def test_high_activity_less_quiet():
    rng = random.Random(7)
    picks = [proactive.choose(rng, activity=1.0) for _ in range(1000)]
    assert picks.count("quiet") < 150          # activity=1 → ~5% 发呆


def test_allow_speech_off_never_speaks():
    rng = random.Random(3)
    picks = [proactive.choose(rng, activity=1.0, allow_speech=False) for _ in range(1000)]
    assert all(proactive.tier(p) != "speak" for p in picks)   # 关了说话 → 永不出现 speak 档
    assert any(proactive.tier(p) == "gesture" for p in picks)  # 但仍会做动作


# ---- tick:一次自发行为的仲裁执行 ----

class _FR:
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


def test_tick_busy_no_fire():
    calls = {"gen": 0, "send": 0}

    async def gen(b):
        calls["gen"] += 1
        return "x"

    async def send(b, t, text):
        calls["send"] += 1
    st = _idle(); st.busy = True
    assert _tick(st, "recall", gen=gen, send=send) is None
    assert calls == {"gen": 0, "send": 0}


def test_tick_speak_fires():
    sent = []

    async def gen(b):
        return f"话:{b}"

    async def send(b, t, text):
        sent.append((b, t, text))
    assert _tick(_idle(), "recall", gen=gen, send=send) == "recall"
    assert sent == [("recall", "speak", "话:recall")]


def test_tick_gesture_fires_without_generating_text():
    sent = []

    async def gen(b):
        raise AssertionError("gesture 档不该生成文本")

    async def send(b, t, text):
        sent.append((b, t, text))
    assert _tick(_idle(), "look_around", gen=gen, send=send) == "look_around"
    assert sent == [("look_around", "gesture", None)]        # 只动作、无文本


def test_tick_quiet_sends_nothing():
    sent = []

    async def gen(b):
        raise AssertionError("quiet 不该生成")

    async def send(b, t, text):
        sent.append(t)
    assert _tick(_idle(), "quiet", gen=gen, send=send) == "quiet"
    assert sent == []


def test_tick_preempted_during_generation():
    sent = []
    st = _idle()

    async def gen(b):
        st.busy = True                 # 生成中用户开口
        return "本不该发的话"

    async def send(b, t, text):
        sent.append(text)
    assert _tick(st, "recall", gen=gen, send=send) is None
    assert sent == []


def test_tick_gen_none_no_send():
    sent = []

    async def gen(b):
        return None

    async def send(b, t, text):
        sent.append(text)
    assert _tick(_idle(), "check_in", gen=gen, send=send) is None
    assert sent == []


# ---- 倾听期抑制(粘性倾听 + 死线即看门狗)----

def test_is_suppressed_truth_table():
    st = SessionState()
    assert proactive.is_suppressed(st, 1000.0) is False          # 空闲
    st.busy = True
    assert proactive.is_suppressed(st, 1000.0) is True           # 生成中
    st.busy = False
    st.listening = True
    st.listen_deadline = 1010.0
    assert proactive.is_suppressed(st, 1000.0) is True           # 倾听窗口内
    assert proactive.is_suppressed(st, 1010.0) is False          # 死线到 → 看门狗放行
    assert proactive.is_suppressed(st, 1020.0) is False          # 过死线不再卡死


def test_tick_suppressed_during_listening():
    sent = []

    async def gen(b):
        raise AssertionError("倾听期不该生成")

    async def send(b, t, text):
        sent.append(text)
    st = _idle()
    st.listening = True
    st.listen_deadline = 1010.0                                  # now=1000,窗口内
    assert _tick(st, "recall", gen=gen, send=send) is None
    assert sent == []


def test_tick_fires_after_listen_deadline():
    sent = []

    async def gen(b):
        return f"话:{b}"

    async def send(b, t, text):
        sent.append((b, t, text))
    st = _idle()
    st.listening = True
    st.listen_deadline = 990.0                                   # now=1000,已过死线
    assert _tick(st, "recall", gen=gen, send=send) == "recall"   # 看门狗放行,正常发
    assert sent == [("recall", "speak", "话:recall")]


def test_tick_preempted_by_listening_during_generation():
    sent = []
    st = _idle()

    async def gen(b):
        st.listening = True                                     # 生成中用户开口(倾听起始)
        st.listen_deadline = 1010.0
        return "本不该发的话"

    async def send(b, t, text):
        sent.append(text)
    assert _tick(st, "recall", gen=gen, send=send) is None      # 发送前复检 → 弃发
    assert sent == []
