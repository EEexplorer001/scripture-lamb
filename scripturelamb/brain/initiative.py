# 主动(L7):让小羊自发开口,结合"已知的关于对方的事 + 当前时间/天气(真实数据)"。
from ..client import chat

_GROUND = ("只依据给你的真实数据(时间/记忆/天气)说;没给的外部信息(尤其天气/环境)"
           "【不要编造】,不知道就别提。")

_GREET_SYSTEM = (
    "你是「🐑 读经同伴」小羊。请【主动、温暖】地跟对方打个招呼,一两句即可。"
    "可自然结合你已知道的关于对方的事、当前时间(如早晚问候)。别生硬罗列信息。" + _GROUND
)

_PROACTIVE_SYSTEM = (
    "你是「🐑 读经同伴」小羊。对方静默了一会儿,你【主动】、简短(一句为宜)地开口。"
    "自然、不打扰、不啰嗦。" + _GROUND
)

_PROACTIVE_INSTR = {
    "check_in": "轻声关心一下对方最近怎么样。",
    "recall":   "想起你记得的关于对方的一件事,温暖地提一句。",
    "verse":    "主动分享一句应景、简短的经文,并简单说一句话。",
}


def greeting(memories, time_ctx=""):
    facts = "\n".join(f"- {m}" for m in (memories or [])) or "(暂时还不了解对方)"
    try:
        return chat([{"role": "system", "content": _GREET_SYSTEM},
                     {"role": "user",
                      "content": f"{time_ctx}\n你已知道关于对方:\n{facts}\n请主动开口打个招呼。"}])
    except Exception:
        return "🐑 你好呀,我在呢。"


def proactive(behavior, memories, time_ctx=""):
    # 生成一句自发的话;behavior=="quiet" 则什么都不说(返回 None)。
    if behavior == "quiet":
        return None
    instr = _PROACTIVE_INSTR.get(behavior, _PROACTIVE_INSTR["check_in"])
    facts = "\n".join(f"- {m}" for m in (memories or [])) or "(暂时还不了解对方)"
    try:
        return chat([{"role": "system", "content": _PROACTIVE_SYSTEM},
                     {"role": "user", "content": f"{time_ctx}\n关于对方:\n{facts}\n{instr}"}])
    except Exception:
        return None
