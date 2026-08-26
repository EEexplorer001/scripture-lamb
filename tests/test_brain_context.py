from scripturelamb.brain.context import Context


def test_empty_history():
    assert Context().history() == []


def test_add_and_order():
    c = Context()
    c.add_user("A")
    c.add_assistant("R1")
    c.add_user("B")
    assert c.history() == [
        {"role": "user", "content": "A"},
        {"role": "assistant", "content": "R1"},
        {"role": "user", "content": "B"},
    ]


def test_caps_to_recent_turns():
    c = Context(max_turns=4)
    for i in range(10):
        c.add_user(f"u{i}")
        c.add_assistant(f"a{i}")
    h = c.history()
    assert len(h) == 4                       # 只留最近 4 条
    assert h[0] == {"role": "user", "content": "u8"}
    assert h[-1] == {"role": "assistant", "content": "a9"}


def test_history_max_turns_override():
    c = Context(max_turns=100)
    for i in range(5):
        c.add_user(f"u{i}")
    assert len(c.history(max_turns=2)) == 2


def test_max_turns_configurable_via_env(monkeypatch):
    monkeypatch.setenv("MEMORY_MAX_TURNS", "3")
    c = Context()                    # 不显式传 → 读环境变量
    for i in range(10):
        c.add_user(f"u{i}")
    assert len(c.history()) == 3


def test_env_invalid_falls_back_to_default(monkeypatch):
    monkeypatch.setenv("MEMORY_MAX_TURNS", "abc")
    assert Context().max_turns == 12
