#!/usr/bin/env python3
# 🐑 读经同伴 (Scripture Lamb) — M0:本地新教圣经问答脑
# 全本地运行:Ollama(LLM + embedding)+ 和合本 RAG,不依赖任何云 API。
import json, os, re, urllib.request, urllib.error
import numpy as np

OLLAMA      = os.environ.get("OLLAMA_URL", "http://localhost:11434")
CHAT_MODEL  = os.environ.get("CHAT_MODEL", "qwen2.5:14b")   # 24GB 内存建议 14b;想更快用 7b
EMBED_MODEL = os.environ.get("EMBED_MODEL", "bge-m3")        # 中文向量
BASE        = os.path.dirname(os.path.abspath(__file__))
BIBLE_PATH  = os.path.join(BASE, "data", "bible.json")   # 双语(和合本 + WEB),由 prep_data.py 生成
INDEX_NPY   = os.path.join(BASE, "data", "cuv_emb.npy")
INDEX_META  = os.path.join(BASE, "data", "cuv_meta.json")
TOP_K       = int(os.environ.get("TOP_K", "6"))

SYSTEM_PROMPT = """你是「🐑 读经同伴」,一只谦卑的小羊,陪伴一位【新教(Protestant)】的弟兄姊妹一起读经。

身份与边界(必须遵守):
- 你【不是牧师】,没有属灵权威;你是同伴,不是权威。
- 只根据【下面提供的圣经经文(和合本,新教66卷正典)】回答,并【务必注明书卷章节出处】。
- 【绝不编造经文】。若提供的经文不足以回答,诚实说明,并建议查考更多经文或请教教会的牧师。
- 遇到【牧养性、危机、重大信仰抉择】的问题,温柔地引导对方寻求【真实的教会与牧师】,不越位下断言。
- 不冒充神、不代表神说话、不施行圣礼/赦罪。
- 语气温暖、谦卑、简洁,用中文回答。
"""

def _post(path, payload):
    req = urllib.request.Request(OLLAMA + path,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=600) as r:
        return json.loads(r.read().decode("utf-8"))

def embed(texts):
    out = _post("/api/embed", {"model": EMBED_MODEL, "input": texts})
    return np.array(out["embeddings"], dtype="float32")

def load_bible():
    with open(BIBLE_PATH, encoding="utf-8") as f:
        return json.load(f)   # 已是 [{"ref","text",...}] 双语

def build_index():
    verses = [v for v in load_bible() if v.get("text", "").strip()]
    print(f"载入 {len(verses)} 节经文,开始一次性 embedding(之后缓存)...", flush=True)
    kept, vecs, B = [], [], 64
    for i in range(0, len(verses), B):
        batch = verses[i:i+B]
        try:
            E = embed([v["text"] for v in batch])
            for v, e in zip(batch, E):
                kept.append(v); vecs.append(e)
        except urllib.error.HTTPError:              # 整批失败 → 逐条重试,跳过坏节
            for v in batch:
                try:
                    vecs.append(embed([v["text"]])[0]); kept.append(v)
                except urllib.error.HTTPError as e:
                    print(f"\n  跳过 {v['ref']}: {e}", flush=True)
        print(f"  {min(i+B, len(verses))}/{len(verses)}", end="\r", flush=True)
    E = np.array(vecs, dtype="float32")
    E /= (np.linalg.norm(E, axis=1, keepdims=True) + 1e-8)
    np.save(INDEX_NPY, E)
    with open(INDEX_META, "w", encoding="utf-8") as f:
        json.dump(kept, f, ensure_ascii=False)
    print(f"\n索引完成:{E.shape}(跳过 {len(verses) - len(kept)} 节)", flush=True)
    return E, kept

def load_index():
    if os.path.exists(INDEX_NPY) and os.path.exists(INDEX_META):
        E = np.load(INDEX_NPY)
        with open(INDEX_META, encoding="utf-8") as f:
            return E, json.load(f)
    return build_index()

def retrieve(query, E, verses, k=TOP_K):
    q = embed([query])[0]; q /= (np.linalg.norm(q) + 1e-8)
    sims = E @ q
    idx = np.argsort(-sims)[:k]
    return [(verses[i]["ref"], verses[i]["text"], float(sims[i])) for i in idx]

# ---- 引用直查(书名 + 章:节),解决"约翰福音3:16"这类编号查询 ----
_REFC = {}
def _ref_maps(verses):
    if _REFC.get("id") == id(verses):
        return _REFC["names"], _REFC["bcv"]
    names, bcv = set(), {}
    for v in verses:
        for field in ("ref", "ref_en"):     # 中文名 + 英文名都可直查
            r = v.get(field)
            if not r:
                continue
            try:
                name, cv = r.rsplit(" ", 1)
                c, vs = cv.split(":")
                names.add(name); bcv[(name, int(c), int(vs))] = v
            except Exception:
                pass
    names = sorted(names, key=len, reverse=True)   # 长名优先,避免"约翰"截断
    _REFC.update(id=id(verses), names=names, bcv=bcv)
    return names, bcv

def lookup_refs(query, verses):
    names, bcv = _ref_maps(verses)
    res = []
    for bn in names:
        start = 0
        while (p := query.find(bn, start)) >= 0:
            m = re.match(r"\s*第?\s*(\d+)\s*[章:：]\s*(\d+)(?:\s*[-~至到]\s*(\d+))?节?",
                         query[p+len(bn):p+len(bn)+24])
            if m:
                c, v1 = int(m.group(1)), int(m.group(2)); v2 = int(m.group(3) or v1)
                for v in range(v1, min(v2, v1 + 20) + 1):
                    hit = bcv.get((bn, c, v))
                    if hit: res.append(hit)
            start = p + len(bn)
    return res

def answer(query, E, verses):
    ref_hits = lookup_refs(query, verses)      # 精确引用直查
    sem_hits = retrieve(query, E, verses)      # 语义检索(主题类)
    seen, hits = set(), []
    for v in ref_hits:
        if v["ref"] not in seen:
            seen.add(v["ref"]); hits.append((v["ref"], v["text"], 1.0))
    for r, t, s in sem_hits:
        if r not in seen:
            seen.add(r); hits.append((r, t, s))
    context = "\n".join(f"[{r}] {t}" for r, t, _ in hits)
    user = (f"参考经文(和合本 + WEB 英文):\n{context}\n\n问题:{query}\n\n"
            "请只根据上面的经文回答,并注明出处;若经文不足以回答,请诚实说明,不要凭记忆补充经文。")
    resp = _post("/api/chat", {"model": CHAT_MODEL, "stream": False,
        "messages": [{"role":"system","content":SYSTEM_PROMPT},
                     {"role":"user","content":user}]})
    return resp["message"]["content"], hits

def main():
    E, verses = load_index()
    print("🐑 读经同伴已就绪。输入问题(:q 退出)")
    while True:
        try:
            q = input("\n你:").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if q in (":q", "quit", "exit"): break
        if not q: continue
        try:
            ans, hits = answer(q, E, verses)
        except urllib.error.URLError as e:
            print(f"[连不上 Ollama:请确认已运行 `ollama serve`、且已拉取模型] {e}"); continue
        print(f"\n🐑 {ans}\n\n  ── 参考经文 ──")
        for ref, _, s in hits:
            print(f"   {ref}  (相似度 {s:.2f})")

if __name__ == "__main__":
    main()
