from scripturelamb.brain import emotion, vocabulary


def test_output_shape_and_validity():
    for mode in ("faith", "life", "professional", "crisis", "???"):
        t = emotion.derive(mode, "随便")
        assert set(t) == {"emotion", "gesture", "intensity", "duration"}
        assert vocabulary.is_valid(t["emotion"], t["gesture"])


def test_crisis_always_comforting():
    assert emotion.derive("crisis", "我很好啊哈哈")["emotion"] == "comforting"


def test_content_drives_emotion_not_just_mode():
    # 同一 life 模式,不同内容 → 不同情绪(多样性)
    assert emotion.derive("life", "我今天好累压力好大")["emotion"] == "comforting"
    assert emotion.derive("life", "太好了谢谢你")["emotion"] == "joyful"
    assert emotion.derive("life", "为什么会这样呢?")["emotion"] == "curious"
    assert emotion.derive("life", "随便说点")["emotion"] == "warm"          # 无线索→默认


def test_faith_content_cues():
    assert emotion.derive("faith", "什么是因信称义?")["emotion"] == "thoughtful"
    assert emotion.derive("faith", "我想敬拜赞美神")["emotion"] == "reverent"
    assert emotion.derive("faith", "我好难过")["emotion"] == "comforting"
    assert emotion.derive("faith", "讲讲约翰福音")["emotion"] == "warm"      # 无线索→默认


def test_professional_question_vs_default():
    assert emotion.derive("professional", "我该怎么报税?")["emotion"] == "thoughtful"
    assert emotion.derive("professional", "报税的事")["emotion"] == "calm"


def test_style_follows_emotion():
    # 情绪不同 → 动作/强度/时长不同(可见多样性)
    joy = emotion.derive("life", "太好了")
    comfort = emotion.derive("life", "我好难过")
    assert joy["gesture"] != comfort["gesture"]
    assert (joy["intensity"], joy["duration"]) != (comfort["intensity"], comfort["duration"])
