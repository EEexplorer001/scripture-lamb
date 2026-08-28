# 表达契约(Expression Vocabulary)——脑↔身的"合同",纯数据,不含任何角度/舵机值。
#
# 大脑只产出这里定义的【语义名】;身体端(树莓派)负责把每个名字细化成
# 具体动画轨迹(角度随时间、逆运动学、插值、以及 idle 呼吸/抖动/噪声等"活气")。
# 换身体/换外形只需重写身体端的映射,大脑与本契约不动。

# 情绪(屏幕脸表情 + 整体基调)
EMOTIONS = {
    "warm", "joyful", "curious", "thoughtful",
    "comforting", "reverent", "playful", "concerned", "calm",
    "attentive",                       # 倾听你说话时的专注神情(身体本地渲染)
}

# 动作(头/身/天线等的命名动作;具体怎么演由身体端决定)
GESTURES = {
    "nod", "tilt", "lean_in", "perk_up",
    "gentle_sway", "look_up", "settle", "none",
}

# 每个情绪的默认风格:emotion -> (gesture, intensity[0~1], duration[秒])
# 不同情绪自带不同动作/强度/时长 —— 情绪一多样,表达自然就多样(语义级多样性)。
# 注:更细的"每次播放抖动/噪声"是身体端"活气层"的事,不在此。
EMOTION_STYLE = {
    "warm":       ("nod",         0.6,  2.0),
    "joyful":     ("tilt",        0.5,  1.5),
    "playful":    ("gentle_sway", 0.6,  1.2),
    "curious":    ("perk_up",     0.55, 1.5),
    "thoughtful": ("look_up",     0.4,  2.0),
    "reverent":   ("look_up",     0.5,  2.5),
    "comforting": ("lean_in",     0.85, 2.5),
    "concerned":  ("lean_in",     0.8,  2.0),
    "calm":       ("settle",      0.3,  1.5),
    "attentive":  ("lean_in",     0.5,  2.0),   # 微微前倾、专注地听
}

# 每种应答模式的默认情绪(内容无明显线索时用)
MODE_DEFAULT_EMOTION = {
    "faith":        "warm",
    "life":         "warm",
    "professional": "calm",
    "crisis":       "comforting",
}
DEFAULT_EMOTION = "calm"


def style(emotion):
    return EMOTION_STYLE.get(emotion, EMOTION_STYLE[DEFAULT_EMOTION])


def is_valid(emotion, gesture):
    return emotion in EMOTIONS and gesture in GESTURES
