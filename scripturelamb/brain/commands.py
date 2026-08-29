# 表达指令(动作/声音)作 LLM 工具 —— 由用户意图触发,与语音解耦(仿 Reachy 共享工具注册表,无 RL)。
# 纯映射:工具调用 → 下行指令规格 {kind,...};orchestrator 据此发 sound/action 下行。
# 运行时开关(默认关):开了才把这些工具挂给模型(避免每句乱做动作 + 单测不受影响)。
import random as _random
from . import vocabulary

_SOUND_NAMES = ["random"] + sorted(vocabulary.EMOTIONS) + ["idle"]   # random=没指定情绪就随便发一个
_CHEERFUL = ("joyful", "playful", "curious", "warm")                 # random 时从这些活泼音里挑
_GESTURES = sorted(g for g in vocabulary.GESTURES if g != "none")

_RUNTIME = {"on": False}                                     # 语音指令默认关,页面可开


def enabled():
    return _RUNTIME["on"]


def set_enabled(on):
    _RUNTIME["on"] = bool(on)


PLAY_SOUND_TOOL = {
    "type": "function",
    "function": {
        "name": "play_sound",
        "description": "发出机器人自己的一声非语言小声音(叫一声/哼一声)。用户说'发个声音/发出点声音/叫一声/哼一个'等**都要调用它**;没指定情绪就传 name='random'。",
        "parameters": {"type": "object",
                       "properties": {"name": {"type": "string", "enum": _SOUND_NAMES}},
                       "required": ["name"]},
    },
}
DO_GESTURE_TOOL = {
    "type": "function",
    "function": {
        "name": "do_gesture",
        "description": "做一个身体动作/表情。**仅当用户明确要求你做动作时**才调用。",
        "parameters": {"type": "object",
                       "properties": {"gesture": {"type": "string", "enum": _GESTURES}},
                       "required": ["gesture"]},
    },
}
COMMAND_TOOLS = [PLAY_SOUND_TOOL, DO_GESTURE_TOOL]
COMMAND_NAMES = {"play_sound", "do_gesture"}


def run_command(name, args):
    # 工具调用 → 下行指令规格(非法值兜底);未知工具 → None。
    args = args or {}
    if name == "play_sound":
        n = args.get("name", "random")
        if n == "random" or n not in _SOUND_NAMES:
            n = _random.choice(_CHEERFUL)               # 没指定/非法 → 随机一个活泼音
        return {"kind": "sound", "name": n}
    if name == "do_gesture":
        g = args.get("gesture", "nod")
        return {"kind": "gesture", "gesture": g if g in vocabulary.GESTURES else "nod"}
    return None
