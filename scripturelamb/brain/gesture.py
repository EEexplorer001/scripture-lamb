# 动作(物理姿态)独立决策:情绪(表情)一直有,但【是否做头/身动作】由这里自主决定。
# 大多数时候返回 "none"(只用屏幕脸表情、不动),只偶尔为强调动一下 —— 不机械点头。
import random as _random
from . import vocabulary

# 各情绪"做物理动作"的概率(共情类更可能倾身,平静类几乎不动)
_P_GESTURE = {
    "comforting": 0.7, "concerned": 0.7, "reverent": 0.5, "curious": 0.5,
    "playful": 0.5, "joyful": 0.4, "warm": 0.35, "thoughtful": 0.3, "calm": 0.15,
}


def decide(emotion, rng=None):
    rng = rng or _random
    if rng.random() < _P_GESTURE.get(emotion, 0.3):
        gesture, _, _ = vocabulary.style(emotion)   # 动就用该情绪对应的动作
        return gesture
    return "none"                                    # 多数时候不动头,只用表情
