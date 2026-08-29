import pytest
from scripturelamb.brain import protocol


def test_state_message():
    assert protocol.state("thinking") == {"type": "state", "phase": "thinking"}


def test_sound_message():
    assert protocol.sound("joyful") == {"type": "sound", "name": "joyful", "origin": "command"}
    assert protocol.sound("idle", origin="proactive")["origin"] == "proactive"


def test_search_message():
    assert protocol.search("标普500") == {"type": "search", "query": "标普500"}


def test_say_delta_and_done():
    assert protocol.say_delta("hi") == {"type": "say_delta", "text": "hi", "origin": "reply"}
    d = protocol.say_done("全文", audio="A", refs=["约翰福音 3:16"])
    assert d["type"] == "say_done" and d["text"] == "全文" and d["audio"] == "A"
    assert d["refs"] == ["约翰福音 3:16"]


def test_action_message_defaults():
    assert protocol.action("warm", "nod") == {
        "type": "action", "emotion": "warm", "gesture": "nod",
        "intensity": 0.5, "duration": 1.5, "origin": "reply"}


def test_action_message_with_intensity_duration():
    assert protocol.action("comforting", "lean_in", intensity=0.85, duration=2.5) == {
        "type": "action", "emotion": "comforting", "gesture": "lean_in",
        "intensity": 0.85, "duration": 2.5, "origin": "reply"}


def test_origin_marks_proactive():
    assert protocol.action("warm", "nod", origin="proactive")["origin"] == "proactive"
    assert protocol.say("你好", origin="proactive")["origin"] == "proactive"
    assert protocol.say("你好")["origin"] == "reply"          # 默认=回复


def test_say_message_defaults():
    assert protocol.say("神爱世人") == {
        "type": "say", "text": "神爱世人", "audio": None, "refs": [], "origin": "reply"}


def test_say_message_with_audio_and_refs():
    m = protocol.say("神爱世人", audio="QUJD", refs=["约翰福音 3:16"])
    assert m["audio"] == "QUJD" and m["refs"] == ["约翰福音 3:16"]


def test_error_message():
    assert protocol.error("坏了") == {"type": "error", "message": "坏了"}


def test_parse_inbound_valid():
    assert protocol.parse_inbound('{"type":"user_text","text":"你好"}') == {
        "type": "user_text", "text": "你好"}


def test_parse_inbound_not_json():
    with pytest.raises(ValueError):
        protocol.parse_inbound("not json")


def test_parse_inbound_missing_type():
    with pytest.raises(ValueError):
        protocol.parse_inbound('{"text":"你好"}')
