# WebSocket JSON 消息:构造(下行)+ 解析(上行)。纯函数。
import json


def state(phase):
    return {"type": "state", "phase": phase}


def action(emotion, gesture, intensity=0.5, duration=1.5, origin="reply"):
    return {"type": "action", "emotion": emotion, "gesture": gesture,
            "intensity": intensity, "duration": duration, "origin": origin}


def say(text, audio=None, refs=None, origin="reply"):
    return {"type": "say", "text": text, "audio": audio, "refs": refs or [], "origin": origin}


def say_delta(text, origin="reply"):
    # 流式:一段文本增量(客户端追加到"正在说"的气泡)
    return {"type": "say_delta", "text": text, "origin": origin}


def say_done(text, audio=None, refs=None, origin="reply"):
    # 流式收尾:全文 + 音频 + 经文(客户端定稿气泡;身体播 audio)
    return {"type": "say_done", "text": text, "audio": audio, "refs": refs or [], "origin": origin}


def error(message):
    return {"type": "error", "message": message}


def search(query):
    # 正在联网搜索(给前端显示"正在搜索xx",像 ChatGPT)
    return {"type": "search", "query": query}


def heard(text):
    # 回显识别到的语音文字(让身体/客户端显示"你说的是…")
    return {"type": "heard", "text": text}


def sound(name, origin="command"):
    # 让身体发出一声非语言小声音(name=情绪/状态名);由语音指令触发,与说话解耦
    return {"type": "sound", "name": name, "origin": origin}


def parse_inbound(raw):
    try:
        msg = json.loads(raw)
    except (ValueError, TypeError) as e:
        raise ValueError(f"invalid json: {e}")
    if not isinstance(msg, dict) or "type" not in msg:
        raise ValueError("message missing 'type'")
    return msg
