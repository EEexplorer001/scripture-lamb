# 共享经文核心(纯,不依赖 Ollama/numpy)。大脑(带 7B 的 L4)与身体(B-cog 降级直查)共用一份。
from .core import (load_bible, cn_to_int, parse_refs, lookup_refs, merge_hits, ref_maps,
                   BASE, BIBLE_PATH)

__all__ = ["load_bible", "cn_to_int", "parse_refs", "lookup_refs", "merge_hits",
           "ref_maps", "BASE", "BIBLE_PATH"]
