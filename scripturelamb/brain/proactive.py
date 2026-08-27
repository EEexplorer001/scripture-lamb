# 主动(自发)决策 + 行为选择 + 一次自发的仲裁执行(tick)。now/rng/gen/send 可注入 → 可测。
# 仲裁核心:主动只在"不忙 + 静默够久 + 冷却过"时才允许发生(那把"不覆盖被动"的锁)。
import random as _random
from dataclasses import dataclass


@dataclass
class SessionState:
    # 会话的单一权威状态(被动路径写,主动路径只读判断)。
    busy: bool = False           # 正在响应用户吗
    last_activity: float = 0.0   # 上次用户活动时间
    last_proactive: float = 0.0  # 上次主动行为时间(冷却用)

# 行为权重(参照 Reachy idle_policy 的 60% 发呆):quiet 占大比例,真宠物多数时候安静。
_BEHAVIORS = (
    ("quiet",    0.60),   # 什么都不发
    ("check_in", 0.15),   # 轻声问候
    ("recall",   0.15),   # 想起你说过的事
    ("verse",    0.10),   # 应景经文
)
BEHAVIOR_NAMES = tuple(n for n, _ in _BEHAVIORS)
_WEIGHTS = tuple(w for _, w in _BEHAVIORS)


def should_act(now, last_activity, last_proactive, busy, threshold, cooldown):
    # 硬保证:正在响应用户(busy)绝不主动;静默不够久不主动;距上次主动太近(冷却)不主动。
    if busy:
        return False
    if now - last_activity < threshold:
        return False
    if now - last_proactive < cooldown:
        return False
    return True


def choose(rng=None, avoid=None):
    rng = rng or _random
    pick = rng.choices(BEHAVIOR_NAMES, weights=_WEIGHTS, k=1)[0]
    # 避免连续重复同一个"非安静"行为(quiet 可重复,安静本就常态)
    if avoid and pick == avoid and pick != "quiet":
        pick = rng.choices(BEHAVIOR_NAMES, weights=_WEIGHTS, k=1)[0]
    return pick


async def tick(state, *, gen, send, clock, rng, threshold, cooldown, avoid=None):
    """一次自发行为的完整仲裁 + 执行。返回本次实际发生的行为名(quiet/其一)或 None(没发)。
    - gen(behavior) -> (async) 文本或 None:生成自发话术(quiet 不会走到这)。
    - send(behavior, text) -> (async):真正下发。
    保证:不忙/冷却/静默不足 → 不发;生成期间用户开口(state.busy 变真)→ 放弃发送(不覆盖被动)。
    """
    now = clock()
    if not should_act(now, state.last_activity, state.last_proactive, state.busy, threshold, cooldown):
        return None
    behavior = choose(rng, avoid=avoid)
    state.last_proactive = now
    if behavior == "quiet":
        return "quiet"                       # 安静:什么都不发
    text = await gen(behavior)
    if text is None or state.busy:           # 生成期间用户开口 → 不发(被动优先)
        return None
    await send(behavior, text)
    return behavior
