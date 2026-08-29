# 确定性命令意图识别:显式"做个动作/发个声音"必出恰好一个动作/声音,不赌 7B 工具调用。
from scripturelamb.brain import command_intent as ci
from scripturelamb.brain import vocabulary


def test_generic_gesture_request_returns_one_gesture():
    c = ci.detect("做个动作吧")
    assert c["kind"] == "gesture" and c["gesture"] in vocabulary.GESTURES and c["gesture"] != "none"


def test_named_gesture_maps_specifically():
    assert ci.detect("点个头")["gesture"] == "nod"
    assert ci.detect("歪歪头")["gesture"] == "tilt"
    assert ci.detect("抬头看看")["gesture"] == "look_up"
    assert ci.detect("凑近一点")["gesture"] == "lean_in"


def test_generic_sound_request_returns_one_sound():
    c = ci.detect("发个声音")
    assert c["kind"] == "sound" and c["name"] in vocabulary.EMOTIONS


def test_named_emotion_sound_maps():
    assert ci.detect("发个开心的声音")["name"] == "joyful"
    assert ci.detect("好奇地叫一声")["name"] == "curious"


def test_sound_wins_when_both_words_present():
    # "声音"是更明确的名词 → 判声音(而非因含"做个"误判动作)
    assert ci.detect("做个声音")["kind"] == "sound"


def test_no_command_returns_none():
    assert ci.detect("约翰福音3:16讲的是什么") is None
    assert ci.detect("今天天气怎么样") is None
    assert ci.detect("") is None


def test_is_pure_command():
    assert ci.is_pure("做个动作吧") is True
    assert ci.is_pure("发个开心的声音") is True
    assert ci.is_pure("点个头") is True


def test_is_not_pure_when_mixed_with_question():
    assert ci.is_pure("点个头,然后讲讲约翰福音三章十六节") is False


def test_ack_is_short():
    assert len(ci.ACK) <= 6
