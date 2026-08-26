# WebSocket JSON 消息:构造(下行)+ 解析(上行)。纯函数。
import json


def state(phase):
    return {"type": "state", "phase": phase}


def action(emotion, gesture, intensity=0.5, duration=1.5):
    return {"type": "action", "emotion": emotion, "gesture": gesture,
            "intensity": intensity, "duration": duration}


def say(text, audio=None, refs=None):
    return {"type": "say", "text": text, "audio": audio, "refs": refs or []}


def error(message):
    return {"type": "error", "message": message}


def parse_inbound(raw):
    try:
        msg = json.loads(raw)
    except (ValueError, TypeError) as e:
        raise ValueError(f"invalid json: {e}")
    if not isinstance(msg, dict) or "type" not in msg:
        raise ValueError("message missing 'type'")
    return msg
