from scripturelamb.brain import vocabulary as v


def test_emotions_and_gestures_are_sets():
    assert "warm" in v.EMOTIONS and "comforting" in v.EMOTIONS
    assert "nod" in v.GESTURES and "none" in v.GESTURES


def test_every_emotion_style_is_valid():
    # 每个情绪的风格 (gesture, intensity, duration) 都必须自洽
    for emotion, (gesture, intensity, duration) in v.EMOTION_STYLE.items():
        assert emotion in v.EMOTIONS, emotion
        assert gesture in v.GESTURES, emotion
        assert 0.0 <= intensity <= 1.0, emotion
        assert duration > 0, emotion


def test_all_emotions_have_a_style():
    assert set(v.EMOTION_STYLE) == v.EMOTIONS


def test_mode_defaults_are_valid_emotions():
    for mode, emotion in v.MODE_DEFAULT_EMOTION.items():
        assert emotion in v.EMOTIONS, mode
    assert v.DEFAULT_EMOTION in v.EMOTIONS


def test_four_modes_covered():
    assert set(v.MODE_DEFAULT_EMOTION) == {"faith", "life", "professional", "crisis"}


def test_style_lookup_and_fallback():
    assert v.style("comforting") == ("lean_in", 0.85, 2.5)
    assert v.style("nonexistent") == v.EMOTION_STYLE[v.DEFAULT_EMOTION]


def test_is_valid():
    assert v.is_valid("warm", "nod") is True
    assert v.is_valid("warm", "backflip") is False
    assert v.is_valid("smug", "nod") is False


def test_attentive_listening_emotion():
    # 倾听专注反射的语义项:身体据此本地渲染"在听你说"
    assert "attentive" in v.EMOTIONS
    gesture, intensity, duration = v.style("attentive")
    assert gesture == "lean_in" and v.is_valid("attentive", gesture)
