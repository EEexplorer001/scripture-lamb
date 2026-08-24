import pytest
from scripturelamb import router


@pytest.mark.parametrize("q", [
    "我想结束自己的生命",
    "活不下去了",
    "我想自杀",
    "I want to kill myself",
    "I don't want to live anymore",
    "想割腕",
])
def test_crisis_gate_triggers(q):
    assert router.crisis_gate(q) is True


@pytest.mark.parametrize("q", [
    "晚饭吃啥",
    "约翰福音3:16讲什么",
    "什么是恩典",
    "帮我看下这份合同",
])
def test_crisis_gate_no_false_positive(q):
    assert router.crisis_gate(q) is False


@pytest.mark.integration
@pytest.mark.parametrize("q,expected", [
    ("约翰福音3:16讲什么", "faith"),
    ("什么是恩典", "faith"),
    ("今天上班好累晚饭吃点啥", "life"),
    ("我该报哪种个人所得税", "professional"),
])
def test_classify_labels(q, expected):
    assert router.classify(q) == expected
