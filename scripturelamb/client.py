# Ollama 本地 HTTP 客户端 + 全局模型配置
import json, os, urllib.request, urllib.error
import numpy as np

OLLAMA      = os.environ.get("OLLAMA_URL", "http://localhost:11434")
CHAT_MODEL  = os.environ.get("CHAT_MODEL", "qwen2.5:14b")
EMBED_MODEL = os.environ.get("EMBED_MODEL", "bge-m3")


def post(path, payload):
    req = urllib.request.Request(OLLAMA + path,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=600) as r:
        return json.loads(r.read().decode("utf-8"))


def chat(messages, model=None):
    resp = post("/api/chat", {"model": model or CHAT_MODEL,
                              "stream": False, "messages": messages})
    return resp["message"]["content"]


def embed(texts):
    out = post("/api/embed", {"model": EMBED_MODEL, "input": texts})
    return np.array(out["embeddings"], dtype="float32")
