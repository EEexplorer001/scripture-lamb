#!/usr/bin/env python3
# 合并 和合本(CUV, 繁体) + WEB(英文) → data/bible.json(双语,按 书:章:节 对齐)
import json, os, re

BASE = os.path.dirname(os.path.abspath(__file__))
D = os.path.join(BASE, "data")

# 66 卷:书号 -> (中文名, 英文名),新教正典顺序
BOOKS = {
 1:("创世记","Genesis"),2:("出埃及记","Exodus"),3:("利未记","Leviticus"),4:("民数记","Numbers"),
 5:("申命记","Deuteronomy"),6:("约书亚记","Joshua"),7:("士师记","Judges"),8:("路得记","Ruth"),
 9:("撒母耳记上","1 Samuel"),10:("撒母耳记下","2 Samuel"),11:("列王纪上","1 Kings"),12:("列王纪下","2 Kings"),
 13:("历代志上","1 Chronicles"),14:("历代志下","2 Chronicles"),15:("以斯拉记","Ezra"),16:("尼希米记","Nehemiah"),
 17:("以斯帖记","Esther"),18:("约伯记","Job"),19:("诗篇","Psalms"),20:("箴言","Proverbs"),
 21:("传道书","Ecclesiastes"),22:("雅歌","Song of Songs"),23:("以赛亚书","Isaiah"),24:("耶利米书","Jeremiah"),
 25:("耶利米哀歌","Lamentations"),26:("以西结书","Ezekiel"),27:("但以理书","Daniel"),28:("何西阿书","Hosea"),
 29:("约珥书","Joel"),30:("阿摩司书","Amos"),31:("俄巴底亚书","Obadiah"),32:("约拿书","Jonah"),
 33:("弥迦书","Micah"),34:("那鸿书","Nahum"),35:("哈巴谷书","Habakkuk"),36:("西番雅书","Zephaniah"),
 37:("哈该书","Haggai"),38:("撒迦利亚书","Zechariah"),39:("玛拉基书","Malachi"),40:("马太福音","Matthew"),
 41:("马可福音","Mark"),42:("路加福音","Luke"),43:("约翰福音","John"),44:("使徒行传","Acts"),
 45:("罗马书","Romans"),46:("哥林多前书","1 Corinthians"),47:("哥林多后书","2 Corinthians"),48:("加拉太书","Galatians"),
 49:("以弗所书","Ephesians"),50:("腓立比书","Philippians"),51:("歌罗西书","Colossians"),52:("帖撒罗尼迦前书","1 Thessalonians"),
 53:("帖撒罗尼迦后书","2 Thessalonians"),54:("提摩太前书","1 Timothy"),55:("提摩太后书","2 Timothy"),56:("提多书","Titus"),
 57:("腓利门书","Philemon"),58:("希伯来书","Hebrews"),59:("雅各书","James"),60:("彼得前书","1 Peter"),
 61:("彼得后书","2 Peter"),62:("约翰一书","1 John"),63:("约翰二书","2 John"),64:("约翰三书","3 John"),
 65:("犹大书","Jude"),66:("启示录","Revelation"),
}

# --- WEB (bolls): [{book:int, chapter, verse, text}] ---
web = json.load(open(os.path.join(D, "web_bolls.json"), encoding="utf-8-sig"))
en = {}
for v in web:
    b = v.get("book")
    if b in BOOKS:
        en[(b, v["chapter"], v["verse"])] = re.sub(r"\s+", " ", v["text"]).strip()
print("WEB 节数(66卷内):", len(en))

# --- CUV (thiagobodruk): [{abbrev, chapters:[[v,v,...],...]}] 正典顺序 ---
cuv = json.load(open(os.path.join(D, "zh_cuv_raw.json"), encoding="utf-8-sig"))
print("CUV 卷数:", len(cuv), "(应为 66)")
zh = {}
for i, book in enumerate(cuv):
    b = i + 1
    if b not in BOOKS:
        continue
    for ci, chap in enumerate(book["chapters"]):
        for vi, text in enumerate(chap):
            zh[(b, ci + 1, vi + 1)] = re.sub(r"\s+", "", text).strip()  # 去掉和合本里的空格
print("CUV 节数:", len(zh))

# --- 合并 ---
keys = sorted(set(zh) | set(en))
out = []
for (b, c, v) in keys:
    if b not in BOOKS:
        continue
    zn, ename = BOOKS[b]
    zt = zh.get((b, c, v), "")
    et = en.get((b, c, v), "")
    parts = [p for p in (zt, et) if p]
    if not parts:
        continue
    out.append({
        "ref": f"{zn} {c}:{v}",
        "ref_en": f"{ename} {c}:{v}",
        "text": "  |  ".join(parts),
    })

json.dump(out, open(os.path.join(D, "bible.json"), "w", encoding="utf-8"), ensure_ascii=False)
print("合并完成 bible.json 节数:", len(out))
print("示例:", out[0]["ref"], "->", out[0]["text"][:60])
# 约翰福音3:16 抽查
for e in out:
    if e["ref"] == "约翰福音 3:16":
        print("约3:16 ->", e["text"][:120]); break
