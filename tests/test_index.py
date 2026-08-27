from scripturelamb import index


def test_parse_refs_single():
    names = ["约翰福音", "诗篇"]
    assert index.parse_refs("约翰福音3:16在讲什么", names) == [("约翰福音", 3, 16, 16)]


def test_parse_refs_chinese_chapter_verse():
    assert index.parse_refs("约翰福音 3章16节", ["约翰福音"]) == [("约翰福音", 3, 16, 16)]


def test_parse_refs_range():
    assert index.parse_refs("约翰福音3:16-18", ["约翰福音"]) == [("约翰福音", 3, 16, 18)]


def test_parse_refs_content_only_no_match():
    assert index.parse_refs("神爱世人", ["约翰福音"]) == []


def test_lookup_refs_exact(sample_verses):
    hits = index.lookup_refs("约翰福音3:16在讲什么", sample_verses)
    assert [h["ref"] for h in hits] == ["约翰福音 3:16"]


def test_lookup_refs_range(sample_verses):
    hits = index.lookup_refs("约翰福音3:16-17", sample_verses)
    assert [h["ref"] for h in hits] == ["约翰福音 3:16", "约翰福音 3:17"]


def test_lookup_refs_english(sample_verses):
    hits = index.lookup_refs("John 3:16", sample_verses)
    assert [h["ref"] for h in hits] == ["约翰福音 3:16"]


def test_merge_hits_ref_first_and_dedup(sample_verses):
    ref_hits = [sample_verses[0]]  # 约翰福音 3:16
    sem_hits = [("约翰福音 3:16", "dup", 0.9), ("诗篇 23:1", "牧者", 0.7)]
    merged = index.merge_hits(ref_hits, sem_hits)
    assert merged[0][0] == "约翰福音 3:16" and merged[0][2] == 1.0   # 引用优先,分数置 1.0
    assert [m[0] for m in merged] == ["约翰福音 3:16", "诗篇 23:1"]   # 去重


def test_cn_to_int():
    assert index.cn_to_int("3") == 3
    assert index.cn_to_int("十六") == 16
    assert index.cn_to_int("二十") == 20
    assert index.cn_to_int("三十五") == 35
    assert index.cn_to_int("一百一十九") == 119


def test_parse_refs_chinese_numerals():
    assert index.parse_refs("约翰福音三章十六节", ["约翰福音"]) == [("约翰福音", 3, 16, 16)]
    assert index.parse_refs("约翰福音三章十六到十八节", ["约翰福音"]) == [("约翰福音", 3, 16, 18)]


def test_lookup_refs_voice_style(sample_verses):
    # 语音式"约翰福音三章十六节"应命中 约翰福音 3:16
    hits = index.lookup_refs("约翰福音三章十六节讲什么", sample_verses)
    assert [h["ref"] for h in hits] == ["约翰福音 3:16"]
