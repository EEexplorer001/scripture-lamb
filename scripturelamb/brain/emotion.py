# 由回答的 mode(+文字)推表达标签(语义,非角度)。纯函数,依赖 vocabulary 契约。
# 身体端把标签映射成自己的渲染(屏幕脸表情 / 头部动作),大脑不关心怎么演。
from . import vocabulary


def derive(mode, text=""):
    e, g, intensity, duration = vocabulary.MODE_EXPRESSION.get(mode, vocabulary.DEFAULT)
    return {"emotion": e, "gesture": g, "intensity": intensity, "duration": duration}
