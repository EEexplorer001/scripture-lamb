from scripturelamb.brain import commands, vocabulary


def test_run_command_play_sound():
    assert commands.run_command("play_sound", {"name": "joyful"}) == {"kind": "sound", "name": "joyful"}
    assert commands.run_command("play_sound", {"name": "random"})["name"] in commands._CHEERFUL   # 随机活泼
    assert commands.run_command("play_sound", {"name": "不存在"})["name"] in commands._CHEERFUL     # 非法名也给个活泼音


def test_run_command_do_gesture():
    assert commands.run_command("do_gesture", {"gesture": "nod"}) == {"kind": "gesture", "gesture": "nod"}
    assert commands.run_command("do_gesture", {"gesture": "backflip"})["gesture"] == "nod"


def test_run_command_unknown_is_none():
    assert commands.run_command("nope", {}) is None


def test_enabled_default_off_and_toggles():
    assert commands.enabled() is False                    # 默认关(单测不受扰)
    try:
        commands.set_enabled(True)
        assert commands.enabled() is True
    finally:
        commands.set_enabled(False)


def test_tool_schemas_use_vocabulary():
    sounds = commands.PLAY_SOUND_TOOL["function"]["parameters"]["properties"]["name"]["enum"]
    assert "joyful" in sounds and "idle" in sounds
    gestures = commands.DO_GESTURE_TOOL["function"]["parameters"]["properties"]["gesture"]["enum"]
    assert "nod" in gestures and "none" not in gestures    # none 不作可调手势
    assert set(gestures) <= vocabulary.GESTURES
