# 主动(自发)决策 + 行为选择 + 一次自发的仲裁执行(tick)。now/rng/gen/send 可注入 → 可测。
# 三档:quiet(发呆) / gesture(只做动作不说话) / speak(说话+动作)。
# 两个旋钮:activity 活跃度(越高越爱主动、越少发呆);allow_speech(关=永不主动说话,只做动作)。
# 仲裁核心:主动只在"不忙 + 静默够久 + 冷却过"时才允许发生(那把"不覆盖被动"的锁)。
import random as _random
from dataclasses import dataclass


@dataclass
class SessionState:
    # 会话单一权威状态(被动路径写,主动路径只读判断)。
    busy: bool = False              # 生成/发送一轮回答中
    last_activity: float = 0.0
    last_proactive: float = 0.0
    # 倾听:用户正在说(VAD 起始到断句之间)。粘性,跨 listening→audio 两条消息。
    listening: bool = False
    listen_deadline: float = 0.0    # 死线即看门狗:过了这个点即使没等到 audio 也不再抑制


def is_suppressed(state, now):
    # 主动是否该噤声:生成中,或"正在听你说"(倾听窗口内,死线前)。
    if state.busy:
        return True
    if state.listening and now < state.listen_deadline:
        return True
    return False


_QUIET = "quiet"
_GESTURE = ("look_around", "nod_along", "perk_up")   # 只做动作、不出声、不说话
_SOUND = ("hum_happy", "hum_curious", "hum_calm")    # 只出声、不做动作、不说话(与动作解耦的独立档)
_SPEAK = ("check_in", "recall", "verse")             # 说话 + 动作
_TIER = {_QUIET: "quiet",
         **{n: "gesture" for n in _GESTURE},
         **{n: "sound" for n in _SOUND},
         **{n: "speak" for n in _SPEAK}}
# gesture 行为 -> (emotion, gesture) 语义(身体据此渲染一个小动作)
_GESTURE_SEMANTIC = {
    "look_around": ("curious", "look_up"),
    "nod_along":   ("warm", "nod"),
    "perk_up":     ("playful", "perk_up"),
}
# sound 行为 -> emotion(身体据此合成一声小 noise;不带动作)
_SOUND_SEMANTIC = {"hum_happy": "joyful", "hum_curious": "curious", "hum_calm": "calm"}
BEHAVIOR_NAMES = (_QUIET,) + _GESTURE + _SOUND + _SPEAK


def tier(behavior):
    return _TIER.get(behavior, "quiet")


def gesture_semantic(behavior):
    return _GESTURE_SEMANTIC.get(behavior, ("curious", "look_up"))


def sound_semantic(behavior):
    return _SOUND_SEMANTIC.get(behavior, "curious")


def scale_interval(base, activity, floor=2.0):
    # 活跃度→间隔:activity 0=base(慢),1≈floor(几秒一次,近乎不停输出表情/动作/声音)。
    # floor 不得超过 base(base 本就很小时别反被抬高)。
    a = min(1.0, max(0.0, activity))
    return max(min(floor, base), base * (1.0 - a))


def should_act(now, last_activity, last_proactive, busy, threshold, cooldown):
    if busy:
        return False
    if now - last_activity < threshold:
        return False
    if now - last_proactive < cooldown:
        return False
    return True


def _weighted(activity, allow_speech):
    activity = min(1.0, max(0.0, activity))
    quiet_w = max(0.05, 0.85 - 0.8 * activity)          # 越活跃 → 越少发呆
    act_w = 1.0 - quiet_w
    speak_share = 0.3 if allow_speech else 0.0          # 说话本就比动作少;关了则为 0
    nonspeak = act_w * (1.0 - speak_share)              # 非说话部分:动作 + 声音独立三七开
    gest_total = nonspeak * 0.6                         # 动作多一些
    snd_total = nonspeak * 0.4                          # 声音少一些
    spk_total = act_w * speak_share
    out = [(_QUIET, quiet_w)]
    for n in _GESTURE:
        out.append((n, gest_total / len(_GESTURE)))
    for n in _SOUND:
        out.append((n, snd_total / len(_SOUND)))
    if allow_speech:
        for n in _SPEAK:
            out.append((n, spk_total / len(_SPEAK)))
    return out


def choose(rng=None, *, activity=0.5, allow_speech=True, avoid=None):
    rng = rng or _random
    cands = _weighted(activity, allow_speech)
    names = [n for n, _ in cands]
    weights = [w for _, w in cands]
    pick = rng.choices(names, weights=weights, k=1)[0]
    if avoid and pick == avoid and pick != _QUIET:
        pick = rng.choices(names, weights=weights, k=1)[0]
    return pick


async def tick(state, *, gen, send, clock, rng, threshold, cooldown,
               activity=0.5, allow_speech=True, avoid=None):
    """一次自发行为的完整仲裁 + 执行。返回本次行为名(quiet/其一)或 None(没发)。
    - gen(behavior) -> (async) 文本或 None:仅 speak 档才调。
    - send(behavior, tier, text) -> (async):tier=="gesture" 时 text=None(只动作)。
    保证:不忙/冷却/静默不足 → 不发;生成期间用户开口(busy 变真)→ 弃发(不覆盖被动)。
    """
    now = clock()
    if not should_act(now, state.last_activity, state.last_proactive,
                      is_suppressed(state, now), threshold, cooldown):
        return None
    behavior = choose(rng, activity=activity, allow_speech=allow_speech, avoid=avoid)
    state.last_proactive = now
    t = tier(behavior)
    if t == "quiet":
        return "quiet"
    text = None
    if t == "speak":
        text = await gen(behavior)
        if text is None:
            return None
    if is_suppressed(state, clock()):    # 生成/发送前用户开口或开始说话 → 弃发(gesture 也让位)
        return None
    await send(behavior, t, text)        # gesture 档 text=None
    return behavior
