# Ollama 本地 HTTP 客户端 + 全局模型配置
import json, os, urllib.request, urllib.error
import numpy as np

OLLAMA      = os.environ.get("OLLAMA_URL", "http://localhost:11434")
CHAT_MODEL  = os.environ.get("CHAT_MODEL", "qwen2.5:14b")
EMBED_MODEL = os.environ.get("EMBED_MODEL", "bge-m3")
# 显式设上下文窗口:Ollama 默认按显存档给(我们机器实测仅 4096),会静默截断历史/记忆。
# 调高以容纳会话历史 + 注入的长期记忆(代价:KV 缓存吃显存)。
NUM_CTX     = int(os.environ.get("OLLAMA_NUM_CTX", "8192"))
# 采样:提高多样性(同问题不再总是同一答案)。不设固定 seed → 每次随机。
TEMPERATURE = float(os.environ.get("TEMPERATURE", "0.9"))
TOP_P       = float(os.environ.get("TOP_P", "0.95"))
NUM_PREDICT = int(os.environ.get("NUM_PREDICT", "220"))   # 回复最大 token 数,防啰嗦(页面可调)

_RT = {"temperature": None, "num_predict": None}          # 运行时覆盖(config 热改)


def set_runtime(temperature=None, num_predict=None):
    if temperature is not None:
        _RT["temperature"] = float(temperature)
    if num_predict is not None:
        _RT["num_predict"] = int(num_predict)


def _options():
    return {"num_ctx": NUM_CTX, "top_p": TOP_P,
            "temperature": _RT["temperature"] if _RT["temperature"] is not None else TEMPERATURE,
            "num_predict": _RT["num_predict"] if _RT["num_predict"] is not None else NUM_PREDICT}


def post(path, payload):
    req = urllib.request.Request(OLLAMA + path,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=600) as r:
        return json.loads(r.read().decode("utf-8"))


def chat(messages, model=None):
    resp = post("/api/chat", {"model": model or CHAT_MODEL,
                              "stream": False, "messages": messages,
                              "options": _options()})
    return resp["message"]["content"]


def chat_full(messages, tools=None, model=None):
    # 返回完整 message dict(含 content 与 tool_calls),供工具调用环用。tools=None 时不带 tools 字段。
    payload = {"model": model or CHAT_MODEL, "stream": False, "messages": messages,
               "options": _options()}
    if tools:
        payload["tools"] = tools
    return post("/api/chat", payload)["message"]


def _parse_stream_line(line):
    # Ollama stream=true 每行一个 JSON:取增量 content 与 done 标志。空/坏行 → (None, False)。
    line = line.strip()
    if not line:
        return None, False
    try:
        obj = json.loads(line)
    except ValueError:
        return None, False
    return obj.get("message", {}).get("content", ""), bool(obj.get("done"))


def chat_stream(messages, model=None):
    # 流式 chat:逐行读 Ollama,yield 文本增量(边生成边出屏)。
    payload = {"model": model or CHAT_MODEL, "stream": True, "messages": messages,
               "options": _options()}
    req = urllib.request.Request(OLLAMA + "/api/chat",
                                 data=json.dumps(payload).encode("utf-8"),
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=600) as r:
        for raw in r:
            delta, done = _parse_stream_line(raw.decode("utf-8", "ignore"))
            if delta:
                yield delta
            if done:
                break


def embed(texts):
    out = post("/api/embed", {"model": EMBED_MODEL, "input": texts})
    return np.array(out["embeddings"], dtype="float32")
