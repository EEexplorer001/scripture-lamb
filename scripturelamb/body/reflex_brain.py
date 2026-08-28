# 身体 B-cog:降级本地脑。连不上主脑时的初级交流 —— 纯逻辑,**不带 LLM**。
# 级联:①经文直查(念经文,无需模型)②模板(问候/道晚安/安慰)③优雅兜底(诚实说"主脑不在")。
# 只依赖 scripture.core(纯);不碰 client/embed/numpy → 离线可用。
from ..scripture import core as scripture


def _zh(verse_text):
    # 经文是双语 "中文  |  English";念的时候只取中文半,更自然。
    return verse_text.split("|")[0].strip()


# 关键词模板:按序匹配(第一个命中即用)。(关键词组, 回话, 情绪)
_TEMPLATES = [
    (("晚安", "睡了", "睡觉", "困了"),       "晚安,愿你今夜睡得平安,主必看顾你。", "comforting"),
    (("早上好", "早安", "早"),               "早上好,新的一天,愿主的恩典与你同在。", "warm"),
    (("谢谢", "感谢", "多谢"),               "不客气,能陪着你就好。", "warm"),
    (("累", "难过", "孤单", "害怕", "担心", "焦虑", "哭"),
     "我在这儿陪着你,别怕。慢慢来,把心交托给主,他知道你的重担。", "comforting"),
    (("你好", "您好", "在吗", "在么", "嗨", "哈喽", "在不在"),
     "我在的,一直陪着你。", "warm"),
]

# 兜底:诚实说明主脑不在,不冒充能答神学/生活难题。
_FALLBACK = "我现在连不上主脑,没法好好想你这句话;但我在这儿陪着你。要不要我给你念段经文?"


class LocalReflexBrain:
    # 降级脑。respond(text) -> {"text","refs","emotion"};全程本地、无模型。
    def __init__(self, verses):
        self.verses = verses

    def respond(self, text):
        t = (text or "").strip()
        # ① 经文直查:念出经文原文(最多 3 节)
        hits = scripture.lookup_refs(t, self.verses)
        if hits:
            body = ";".join(_zh(h["text"]) for h in hits[:3])
            return {"text": body, "refs": [h["ref"] for h in hits[:3]], "emotion": "reverent"}
        # ② 模板
        for keys, reply, emo in _TEMPLATES:
            if any(k in t for k in keys):
                return {"text": reply, "refs": [], "emotion": emo}
        # ③ 优雅兜底(诚实)
        return {"text": _FALLBACK, "refs": [], "emotion": "comforting"}
