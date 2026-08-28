# 工具调用环(L4):WORLD_SENSE 开时模型可调 web_search。全打桩,不依赖真 Ollama/网络。
from scripturelamb import app
from scripturelamb.brain import world


def _boom(*a, **k):
    raise AssertionError("不该被调用")


def test_tools_disabled_uses_plain_chat(monkeypatch):
    monkeypatch.setattr(world, "tools_enabled", lambda: False)
    monkeypatch.setattr(app, "chat", lambda msgs: "纯本地答")
    monkeypatch.setattr(app, "chat_full", _boom)                 # 关时绝不走工具路径
    assert app._chat_with_tools([{"role": "user", "content": "hi"}]) == "纯本地答"


def test_no_tool_call_returns_content(monkeypatch):
    monkeypatch.setattr(world, "tools_enabled", lambda: True)
    monkeypatch.setattr(app, "chat_full", lambda msgs, tools=None: {"content": "直接答", "tool_calls": None})
    assert app._chat_with_tools([{"role": "user", "content": "hi"}]) == "直接答"


def test_one_tool_call_executes_then_answers(monkeypatch):
    monkeypatch.setattr(world, "tools_enabled", lambda: True)
    n = {"c": 0}

    def fake_chat_full(msgs, tools=None):
        n["c"] += 1
        if n["c"] == 1:
            return {"content": "", "tool_calls": [
                {"function": {"name": "web_search", "arguments": {"query": "标普500"}}}]}
        assert any(m.get("role") == "tool" for m in msgs)        # 第二次:工具结果已喂回
        return {"content": "据搜索:约5600点", "tool_calls": None}
    monkeypatch.setattr(app, "chat_full", fake_chat_full)
    monkeypatch.setattr(world, "run_tool", lambda name, args: f"结果[{args['query']}]")
    out = app._chat_with_tools([{"role": "user", "content": "标普500"}])
    assert out == "据搜索:约5600点" and n["c"] == 2


def test_voice_command_collected_and_decoupled(monkeypatch):
    # 语音指令开:模型调 play_sound → 收进 commands 出参(与回复文本解耦),照常给出文本
    from scripturelamb.brain import commands as cm
    monkeypatch.setattr(world, "tools_enabled", lambda: False)      # 世界模式关
    monkeypatch.setattr(cm, "enabled", lambda: True)               # 语音指令开
    n = {"c": 0}

    def fake_chat_full(msgs, tools=None):
        n["c"] += 1
        if n["c"] == 1:
            return {"content": "", "tool_calls": [
                {"function": {"name": "play_sound", "arguments": {"name": "joyful"}}}]}
        return {"content": "好呀~", "tool_calls": None}
    monkeypatch.setattr(app, "chat_full", fake_chat_full)
    cmds = []
    out = app._chat_with_tools([{"role": "user", "content": "发个开心的声音"}], commands=cmds)
    assert out == "好呀~" and cmds == [{"kind": "sound", "name": "joyful"}]


def test_bounded_rounds_no_infinite_loop(monkeypatch):
    monkeypatch.setattr(world, "tools_enabled", lambda: True)
    tool_rounds = {"c": 0}

    def always_tool(msgs, tools=None):
        if tools is None:                                       # 收尾那次(不带工具)
            return {"content": "最终收尾", "tool_calls": None}
        tool_rounds["c"] += 1
        return {"content": "", "tool_calls": [
            {"function": {"name": "web_search", "arguments": {"query": "x"}}}]}
    monkeypatch.setattr(app, "chat_full", always_tool)
    monkeypatch.setattr(world, "run_tool", lambda name, args: "r")
    out = app._chat_with_tools([{"role": "user", "content": "x"}], max_rounds=3)
    assert out == "最终收尾" and tool_rounds["c"] == 3            # 有界:3 轮后收尾,不无限
