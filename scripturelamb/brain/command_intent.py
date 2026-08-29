# 确定性命令意图识别:显式"做个动作/发个声音/点头/叫一声"→ 恰好一个动作/声音下行。
# 为什么不靠 LLM 工具调用:7B 对显式命令不可靠——一次喷十几个 do_gesture,下次又完全不调、
# 把命令当闲聊答废话。命令是祈使句,规则匹配比赌模型心情稳。复用 commands.run_command 归一化。
# 仿 Reachy 的是"自主表达用工具";用户**明确下令**这类走确定性,不冲突,也不是 RL。
import random as _random
from . import commands, vocabulary

ACK = "好~"                                        # 纯命令的极简致意(不跑模型,保证简短、无废话)

# ---- 声音:触发词 + 情绪词 ----
_SOUND_WORDS = ("声音", "叫一声", "叫两声", "叫一叫", "叫一下", "叫唤", "哼一", "哼个", "哼两声",
                "吭一", "出点声", "出个声", "发点声", "发个声", "嗯一声")
_SOUND_EMO = {  # 中文情绪 → 声音情绪(缺省 random,由 run_command 取活泼音)
    "开心": "joyful", "高兴": "joyful", "欢": "joyful",
    "好奇": "curious", "顽皮": "playful", "调皮": "playful", "淘气": "playful",
    "温暖": "warm", "暖": "warm", "平静": "calm", "安静": "calm",
    "担心": "concerned", "关切": "concerned", "敬": "reverent", "专注": "attentive",
    "沉思": "thoughtful", "安慰": "comforting",
}

# ---- 动作:触发词 + 具体手势名映射 ----
_GESTURE_MAP = {  # 中文 → 具体手势(优先匹配更长的键)
    "点点头": "nod", "点头": "nod", "点个头": "nod",
    "歪歪头": "tilt", "歪头": "tilt", "偏头": "tilt",
    "凑近": "lean_in", "靠近": "lean_in",
    "抬头": "look_up", "仰头": "look_up",
    "打起精神": "perk_up", "竖起": "perk_up", "精神": "perk_up",
    "摇摆": "gentle_sway", "摆一摆": "gentle_sway", "晃一晃": "gentle_sway", "晃晃": "gentle_sway",
    "坐好": "settle", "安定": "settle",
}
_GESTURE_WORDS = tuple(_GESTURE_MAP) + ("动作", "表情", "摆", "晃")   # 泛指也算动作意图
_GENERIC_GESTURES = ("nod", "tilt", "look_up", "perk_up", "gentle_sway", "lean_in")  # 泛指"做个动作"随机取一个

_FILLER = ("请", "帮我", "帮", "给我", "能不能", "可以", "麻烦", "一下", "一个", "然后", "接着",
           "你", "我", "想", "让", "看看", "看", "来", "做", "发", "出", "个", "两", "声",
           "地", "的", "了", "吧", "呀", "啊", "嘛", "呢", "再", "一", "点")


def _emotion_for_sound(text):
    for zh, emo in _SOUND_EMO.items():
        if zh in text:
            return emo
    return "random"                                # 没指定 → run_command 取一个活泼音


def _gesture_for(text):
    for zh in sorted(_GESTURE_MAP, key=len, reverse=True):   # 先匹配更长的键(点点头 先于 点头)
        if zh in text:
            return _GESTURE_MAP[zh]
    return _random.choice(_GENERIC_GESTURES)       # 泛指"做个动作"→ 随机一个(避免总是点头)


def detect(text):
    # 显式命令 → 恰好一个 {"kind":...} 指令;非命令 → None。声音词更明确,优先判声音。
    t = (text or "").strip()
    if not t:
        return None
    if any(w in t for w in _SOUND_WORDS):
        return commands.run_command("play_sound", {"name": _emotion_for_sound(t)})
    if any(w in t for w in _GESTURE_WORDS):
        return commands.run_command("do_gesture", {"gesture": _gesture_for(t)})
    return None


def is_pure(text):
    # 文本是否"基本只是这条命令"(→ 回极简致意、不跑模型)。剥掉命令词+情绪词+虚词后近乎空即纯命令。
    t = (text or "").strip()
    for w in list(_SOUND_WORDS) + list(_GESTURE_WORDS) + list(_SOUND_EMO) + list(_FILLER):
        t = t.replace(w, "")
    return len(t.strip()) <= 2
