# 路由:危机关键词硬兜底(确定性) + 本地 LLM 分类其余三类
import re
from .client import chat

# 危机/安全关键词(中英)。原则:宁误报不漏报。
_CRISIS = re.compile(
    "|".join([
        "自杀", "自尽", "轻生", "想死", "不想活", "活不下去", "活不下来",
        "结束生命", "结束自己", "了结自己", "一了百了", "想不开",
        "自残", "自伤", "伤害自己", "割腕", "跳楼", "上吊",
        "suicide", "kill myself", "killing myself", "end my life",
        "ending my life", "want to die", "don'?t want to live",
        "hurt myself", "self[ -]?harm", "take my life",
    ]),
    re.IGNORECASE,
)


def crisis_gate(query):
    return bool(_CRISIS.search(query))


_CLASSIFY_SYSTEM = (
    "你是一个意图分类器。把用户输入分到下列三类之一,"
    "只输出一个英文单词标签,不要任何多余内容:\n"
    "- faith: 关于圣经/信仰/神/祷告/教义/罪/救恩,或重大道德伦理(如离婚、堕胎)\n"
    "- professional: 需要法律/医疗/财务/税务等持牌专业意见\n"
    "- life: 日常生活、情绪、闲聊、实用建议\n"
    "只输出 faith / professional / life 其中之一。"
)


def classify(query):
    try:
        out = chat([{"role": "system", "content": _CLASSIFY_SYSTEM},
                    {"role": "user", "content": query}]).strip().lower()
    except Exception:
        return "life"
    for label in ("faith", "professional", "life"):
        if label in out:
            return label
    return "life"   # 解析失败 → 最安全降级
