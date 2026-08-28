# 圣经建索引 / 语义检索(embedding 部分)。纯经文核心(载入/引用直查/合并)在 scripture.core,
# 这里再导出以保持 index.parse_refs 等旧接口不变(app/测试零改动)。
import json, os
import numpy as np
from .client import embed
from .scripture.core import (BASE, BIBLE_PATH, load_bible, cn_to_int,  # noqa: F401 (再导出)
                             parse_refs, lookup_refs, merge_hits, ref_maps)

INDEX_NPY  = os.path.join(BASE, "data", "cuv_emb.npy")
INDEX_META = os.path.join(BASE, "data", "cuv_meta.json")
TOP_K      = int(os.environ.get("TOP_K", "6"))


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
