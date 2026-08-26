# 长期记忆(跨会话)。持久化"用户真正说过的事实"+ bge-m3 向量,按相关性检索。
# 复用 client.embed;单用户量小,brute-force 余弦够用。不含角度/身体逻辑(纯大脑 L5)。
import json, os
import numpy as np
from ..client import embed


class MemoryStore:
    def __init__(self, path):
        self.path = path
        self.facts = []                              # list[str]
        self._emb = np.zeros((0, 0), dtype="float32")
        self._load()

    def _facts_path(self):
        return os.path.join(self.path, "facts.jsonl")

    def _emb_path(self):
        return os.path.join(self.path, "emb.npy")

    def _load(self):
        fp, ep = self._facts_path(), self._emb_path()
        if os.path.exists(fp) and os.path.exists(ep):
            with open(fp, encoding="utf-8") as f:
                self.facts = [json.loads(line)["text"] for line in f if line.strip()]
            self._emb = np.load(ep)

    def _save(self):
        os.makedirs(self.path, exist_ok=True)
        with open(self._facts_path(), "w", encoding="utf-8") as f:
            for t in self.facts:
                f.write(json.dumps({"text": t}, ensure_ascii=False) + "\n")
        np.save(self._emb_path(), self._emb)

    def add(self, text):
        text = (text or "").strip()
        if not text:
            return
        v = embed([text])[0]
        v = v / (np.linalg.norm(v) + 1e-8)
        self.facts.append(text)
        self._emb = np.vstack([self._emb, v]) if self._emb.size else v[None, :]
        self._save()

    def retrieve(self, query, k=5):
        if not self.facts:
            return []
        q = embed([query])[0]
        q = q / (np.linalg.norm(q) + 1e-8)
        sims = self._emb @ q
        idx = np.argsort(-sims)[:k]
        return [self.facts[i] for i in idx]
