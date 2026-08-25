# 由回答的 mode(+文字)推情绪/动作语义标签。纯函数。
# 身体端把标签映射成自己的渲染(屏幕脸表情 / 头部动作),大脑不关心怎么演。
_MAP = {
    "faith":        ("warm",      "nod"),
    "life":         ("cheerful",  "tilt"),
    "professional": ("neutral",   "none"),
    "crisis":       ("concerned", "lean_in"),
}


def derive(mode, text=""):
    e, g = _MAP.get(mode, ("neutral", "none"))
    return {"emotion": e, "gesture": g}
