from scripturelamb.brain import normalize


def test_traditional_to_simplified():
    assert normalize.to_simplified("約翰福音三章十六節") == "约翰福音三章十六节"


def test_empty_safe():
    assert normalize.to_simplified("") == ""
    assert normalize.to_simplified(None) is None
