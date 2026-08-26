# 表达契约(Expression Vocabulary)——脑↔身的"合同",纯数据,不含任何角度/舵机值。
#
# 大脑只产出这里定义的【语义名】;身体端(树莓派)负责把每个名字细化成
# 具体动画轨迹(角度随时间、逆运动学、插值)。换身体/换外形只需重写身体端的
# 映射,大脑与本契约不动。这份词表就是身体端要实现的清单。

# 情绪(屏幕脸表情 + 整体基调)
EMOTIONS = {
    "warm", "joyful", "curious", "thoughtful",
    "comforting", "reverent", "playful", "concerned", "calm",
}

# 动作(头/身/天线等的命名动作;具体怎么演由身体端决定)
GESTURES = {
    "nod", "tilt", "lean_in", "perk_up",
    "gentle_sway", "look_up", "settle", "none",
}

# 四种应答模式 -> (emotion, gesture, intensity[0~1], duration[秒])
# intensity/duration 是给身体端的强度/时长提示(仍非角度),身体可据此缩放动画。
MODE_EXPRESSION = {
    "faith":        ("warm",       "nod",     0.6,  2.0),
    "life":         ("joyful",     "tilt",    0.5,  1.5),
    "professional": ("calm",       "none",    0.3,  1.0),
    "crisis":       ("comforting", "lean_in", 0.85, 2.5),
}

# 兜底表达(未知/异常时)
DEFAULT = ("calm", "settle", 0.3, 1.5)


def is_valid(emotion, gesture):
    return emotion in EMOTIONS and gesture in GESTURES
