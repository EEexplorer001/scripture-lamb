# 圣经载入 / 建索引 / 语义检索 / 引用直查 / 结果合并
import json, os, re
import numpy as np
from .client import embed

BASE       = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BIBLE_PATH = os.path.join(BASE, "data", "bible.json")
INDEX_NPY  = os.path.join(BASE, "data", "cuv_emb.npy")
INDEX_META = os.path.join(BASE, "data", "cuv_meta.json")
TOP_K      = int(os.environ.get("TOP_K", "6"))


def load_bible():
    with open(BIBLE_PATH, encoding="utf-8") as f:
        return json.load(f)


def build_index():
    verses = [v for v in load_bible() if v.get("text", "").strip()]
    print(f"载入 {len(verses)} 节经文,开始一次性 embedding...", flush=True)
    kept, vecs, B = [], [], 64
    for i in range(0, len(verses), B):
        batch = verses[i:i+B]
        E = embed([v["text"] for v in batch])
        for v, e in zip(batch, E):
            kept.append(v); vecs.append(e)
        print(f"  {min(i+B, len(verses))}/{len(verses)}", end="\r", flush=True)
    E = np.array(vecs, dtype="float32")
    E /= (np.linalg.norm(E, axis=1, keepdims=True) + 1e-8)
    np.save(INDEX_NPY, E)
    with open(INDEX_META, "w", encoding="utf-8") as f:
        json.dump(kept, f, ensure_ascii=False)
    print(f"\n索引完成:{E.shape}", flush=True)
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


# ---- 引用直查 ----
_REFC = {}


def _ref_maps(verses):
    if _REFC.get("id") == id(verses):
        return _REFC["names"], _REFC["bcv"]
    names, bcv = set(), {}
    for v in verses:
        for field in ("ref", "ref_en"):
            r = v.get(field)
            if not r:
                continue
            try:
                name, cv = r.rsplit(" ", 1)
                c, vs = cv.split(":")
                names.add(name); bcv[(name, int(c), int(vs))] = v
            except Exception:
                pass
    names = sorted(names, key=len, reverse=True)
    _REFC.update(id=id(verses), names=names, bcv=bcv)
    return names, bcv


_CN_DIGIT = {"零": 0, "〇": 0, "一": 1, "二": 2, "两": 2, "三": 3, "四": 4,
             "五": 5, "六": 6, "七": 7, "八": 8, "九": 9}
_NUM = r"[\d零〇一二三四五六七八九十百两]+"   # 阿拉伯或中文数字


def cn_to_int(s):
    # 阿拉伯或中文数字 → 整数(到几百,够章节;如"三章十六节"里的 三/十六)
    if s.isdigit():
        return int(s)
    section = num = 0
    for ch in s:
        if ch in _CN_DIGIT:
            num = _CN_DIGIT[ch]
        elif ch == "十":
            section += (num or 1) * 10
            num = 0
        elif ch == "百":
            section += (num or 1) * 100
            num = 0
    return section + num


def parse_refs(query, names):
    out = []
    pat = re.compile(rf"\s*第?\s*({_NUM})\s*[章:：]\s*({_NUM})(?:\s*[-~至到]\s*({_NUM}))?节?")
    for bn in names:
        start = 0
        while (p := query.find(bn, start)) >= 0:
            m = pat.match(query[p+len(bn):p+len(bn)+24])
            if m:
                c, v1 = cn_to_int(m.group(1)), cn_to_int(m.group(2))
                v2 = cn_to_int(m.group(3)) if m.group(3) else v1
                out.append((bn, c, v1, v2))
            start = p + len(bn)
    return out


def lookup_refs(query, verses):
    names, bcv = _ref_maps(verses)
    res = []
    for bn, c, v1, v2 in parse_refs(query, names):
        for v in range(v1, min(v2, v1 + 20) + 1):
            hit = bcv.get((bn, c, v))
            if hit:
                res.append(hit)
    return res


def merge_hits(ref_hits, sem_hits):
    seen, hits = set(), []
    for v in ref_hits:
        if v["ref"] not in seen:
            seen.add(v["ref"]); hits.append((v["ref"], v["text"], 1.0))
    for r, t, s in sem_hits:
        if r not in seen:
            seen.add(r); hits.append((r, t, s))
    return hits
