# 主动(自发)决策 + 行为选择。纯逻辑,now/rng 可注入 → 可测。
# 仲裁核心:主动只在"不忙 + 静默够久 + 冷却过"时才允许发生(那把"不覆盖被动"的锁)。
import random as _random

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
