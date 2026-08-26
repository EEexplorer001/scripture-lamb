from scripturelamb.brain import vocabulary as v


def test_emotions_and_gestures_are_sets():
    assert "warm" in v.EMOTIONS and "comforting" in v.EMOTIONS
    assert "nod" in v.GESTURES and "none" in v.GESTURES


def test_every_mode_maps_to_valid_expression():
    # 每个 mode 的 (emotion, gesture) 都必须在词表内(契约自洽)
    for mode, (emotion, gesture, intensity, duration) in v.MODE_EXPRESSION.items():
        assert emotion in v.EMOTIONS, mode
        assert gesture in v.GESTURES, mode
        assert 0.0 <= intensity <= 1.0, mode
        assert duration > 0, mode


def test_default_is_valid():
    emotion, gesture, intensity, duration = v.DEFAULT
    assert emotion in v.EMOTIONS and gesture in v.GESTURES
    assert 0.0 <= intensity <= 1.0 and duration > 0


def test_is_valid():
    assert v.is_valid("warm", "nod") is True
    assert v.is_valid("warm", "backflip") is False
    assert v.is_valid("smug", "nod") is False


def test_four_modes_covered():
    assert set(v.MODE_EXPRESSION) == {"faith", "life", "professional", "crisis"}
