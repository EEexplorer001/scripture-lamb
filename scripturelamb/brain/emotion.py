# 按【内容】推情绪/动作语义标签(语义级多样性,非角度)。纯函数,依赖 vocabulary 契约。
# 不再只按 mode 死板映射:同样是聊天,难过→comforting、开心→joyful、提问→curious…
# 身体端把标签映射成自己的渲染 + 有机活气(抖动/噪声),大脑不关心怎么演。
from . import vocabulary

_DISTRESS = ("累", "难过", "难受", "压力", "焦虑", "担心", "害怕", "怕",
             "孤独", "哭", "痛苦", "绝望", "烦", "沮丧", "失落", "撑不住", "崩溃")
_HAPPY = ("谢谢", "太好了", "开心", "高兴", "哈哈", "真好", "感恩", "好棒", "兴奋")
_PLAYFUL = ("呵呵", "嘿", "无聊", "好玩", "开玩笑", "逗")
_QUESTION = ("?", "?", "为什么", "怎么", "如何", "什么是", "是什么", "含义", "意思", "可以吗")
_REVERENT = ("祷告", "敬拜", "赞美", "荣耀", "感谢神", "颂赞")


def _has(text, cues):
    return any(c in text for c in cues)


def _pick(mode, user_text):
    if mode == "crisis":
        return "comforting"                          # 安全:危机固定,不受启发式影响
    if mode == "professional":
        return "thoughtful" if _has(user_text, _QUESTION) else "calm"
    # faith / life:按用户这句话的内容选
    if _has(user_text, _DISTRESS):
        return "comforting"
    if _has(user_text, _HAPPY):
        return "joyful"
    if mode == "faith" and _has(user_text, _REVERENT):
        return "reverent"
    if _has(user_text, _PLAYFUL):
        return "playful"
    if _has(user_text, _QUESTION):
        return "thoughtful" if mode == "faith" else "curious"
    return vocabulary.MODE_DEFAULT_EMOTION.get(mode, vocabulary.DEFAULT_EMOTION)


def derive(mode, user_text="", answer_text=""):
    emotion = _pick(mode, user_text)
    gesture, intensity, duration = vocabulary.style(emotion)
    return {"emotion": emotion, "gesture": gesture,
            "intensity": intensity, "duration": duration}
