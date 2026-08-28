#!/usr/bin/env python3
# 真·端到端回归基线(P2):真 Ollama + 真 WebSocket + 真 STT/TTS,断因果链。
# 不进 pytest(要真环境、慢);任一场景红 → exit 1。用法:
#   ./.venv/bin/python scripts/e2e_regression.py            # 全跑
#   ./.venv/bin/python scripts/e2e_regression.py --only S3  # 只跑一条
import argparse, asyncio, base64, json, os, sys, tempfile, shutil, time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))  # 仓库根入 path

# TTS 默认走本地 say:回归基线要确定、不依赖外网(edge 另有单测,可用 TTS_BACKEND=edge 覆盖)。
os.environ.setdefault("TTS_BACKEND", "say")

import websockets
from scripturelamb import index
from scripturelamb.brain import server, tts, stt
from scripturelamb.brain.memory import MemoryStore

MAX = 32 * 1024 * 1024
_PORT = 8850                      # 每个场景自起一台,端口自增,互不干扰
E = VERSES = None                 # 全局共享索引(embedding 只载一次)


def _next_port():
    global _PORT
    _PORT += 1
    return _PORT


def _mk_server(port, **kw):
    return server.serve(E, VERSES, host="127.0.0.1", port=port, **kw)


def _connect(port):
    return websockets.connect(f"ws://127.0.0.1:{port}", max_size=MAX)


async def _collect_until(ws, done, timeout):
    # 收下行直到 done(msg) 为真;返回一路收到的全部消息。
    outs = []
    while True:
        o = json.loads(await asyncio.wait_for(ws.recv(), timeout))
        outs.append(o)
        if done(o):
            return outs


async def _turn(ws, text, timeout=120):
    # 一轮问答:发 user_text,收到 state(idle) 收尾即止。
    await ws.send(json.dumps({"type": "user_text", "text": text}))
    return await _collect_until(
        ws, lambda o: o.get("type") == "state" and o.get("phase") == "idle", timeout)


def _last_say(outs):
    # 流式回复收尾是 say_done(带全文+音频+refs);主动/问候仍是 say
    says = [o for o in outs if o.get("type") in ("say_done", "say")]
    return says[-1] if says else None


def _jaccard(a, b):
    sa, sb = set(a), set(b)
    return len(sa & sb) / len(sa | sb) if (sa | sb) else 0.0


def _audio_ok(b64):
    # base64 → 有效音频字节(WAV RIFF / MP3 帧头 或 ID3),且非空壳。
    if not b64:
        return False, "audio 为空"
    raw = base64.b64decode(b64)
    if len(raw) < 1024:
        return False, f"音频过小 {len(raw)}B"
    head = raw[:4]
    ok = head[:4] == b"RIFF" or head[:3] == b"ID3" or raw[0] == 0xFF
    return ok, f"{len(raw)}B magic={raw[:4]!r}"


# ---------------- 场景 ----------------

async def s1_scripture_lookup():
    # 经文直查:refs 是直查结果(不依赖 LLM 随机),断它命中 John 3:16。
    port = _next_port()
    async with _mk_server(port, idle_threshold=1e9, idle_cooldown=1e9):
        async with _connect(port) as ws:
            outs = await _turn(ws, "约翰福音3:16讲的是什么？")
    say = _last_say(outs)
    refs = say.get("refs", []) if say else []
    ok = any("约翰福音" in r and "3:16" in r for r in refs)
    return ok, f"refs={refs} | say={'有' if say else '无'}"


async def s2_normalization():
    # 归一化:繁体书名 + 中文数字章节 → 同一节(经 to_simplified + cn_to_int)。
    port = _next_port()
    async with _mk_server(port, idle_threshold=1e9, idle_cooldown=1e9):
        async with _connect(port) as ws:
            outs = await _turn(ws, "約翰福音三章十六節說的是什麼？")
    say = _last_say(outs)
    refs = say.get("refs", []) if say else []
    ok = any("约翰福音" in r and "3:16" in r for r in refs)
    return ok, f"refs={refs}(繁体+中文数字应解析到 3:16)"


async def s3_tts_audio():
    # TTS 真出声:say.audio 解码后是有效音频(非只判非空)。
    port = _next_port()
    async with _mk_server(port, idle_threshold=1e9, idle_cooldown=1e9):
        async with _connect(port) as ws:
            outs = await _turn(ws, "请用一句话安慰我。")
    say = _last_say(outs)
    ok, detail = _audio_ok(say.get("audio") if say else None)
    return ok, f"backend={os.environ.get('TTS_BACKEND')} | {detail}"


async def s4_short_term_memory():
    # 短期记忆:同一连接内,第二轮记起第一轮说的名字。
    port = _next_port()
    async with _mk_server(port, idle_threshold=1e9, idle_cooldown=1e9):
        async with _connect(port) as ws:
            await _turn(ws, "你好，我叫小明。")
            outs = await _turn(ws, "我刚才说我叫什么名字？")
    say = _last_say(outs)
    txt = say.get("text", "") if say else ""
    return ("小明" in txt), f"回答={txt!r}(应含'小明')"


async def s5_long_term_memory():
    # 长期记忆:连接A 入库事实 → 新连接B 能召回(共享 MemoryStore,不在同连接蒙混)。
    port = _next_port()
    tmp = tempfile.mkdtemp(prefix="e2e_mem_")
    try:
        mem = MemoryStore(tmp)
        async with _mk_server(port, memory=mem, idle_threshold=1e9, idle_cooldown=1e9):
            async with _connect(port) as wsA:              # A:说出并入库
                await _turn(wsA, "请记住,我叫小明,我最喜欢的经卷是诗篇。")
            facts = len(mem.facts)
            async with _connect(port) as wsB:              # B:全新连接,应召回
                outs = await _turn(wsB, "你还记得我叫什么名字吗？")
        say = _last_say(outs)
        txt = say.get("text", "") if say else ""
        return ("小明" in txt), f"入库事实数={facts} | 新连接回答={txt!r}(应含'小明')"
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


async def s6_stt_roundtrip():
    # STT 往返:TTS 合成一句中文 → 作 audio 上行 → heard 与原句宽松匹配(允许同音字偏差)。
    if not stt.available():
        return None, "whisper 不可用,SKIP"
    phrase = "愿主赐福给你平安"
    wav = tts._say(phrase)                                  # 本地 say → 16k WAV 字节
    b64 = base64.b64encode(wav).decode("ascii")
    port = _next_port()
    async with _mk_server(port, idle_threshold=1e9, idle_cooldown=1e9):
        async with _connect(port) as ws:
            await ws.send(json.dumps({"type": "audio", "data": b64, "rate": 16000}))
            outs = await _collect_until(
                ws, lambda o: o.get("type") == "state" and o.get("phase") == "idle", 120)
    heard = next((o for o in outs if o.get("type") == "heard"), None)
    if not heard:
        return False, "无 heard 回显"
    sim = _jaccard(phrase, heard["text"])
    return (sim >= 0.5), f"原句={phrase!r} 识别={heard['text']!r} 相似度={sim:.2f}(阈值0.5)"


async def s7_proactive_speech_off():
    # 主动说话【关】:窗口内应见主动 action,但绝无主动 say(硬保证)。
    port = _next_port()
    collected = []
    async with _mk_server(port, allow_speech=False, idle_threshold=0.25, idle_cooldown=0.0):
        async with _connect(port) as ws:
            await ws.send(json.dumps({"type": "hello"}))
            deadline = None
            while True:
                try:
                    o = json.loads(await asyncio.wait_for(ws.recv(), 8.0))
                    collected.append(o)
                    if o.get("type") == "action" and o.get("origin") == "proactive" and deadline is None:
                        deadline = time.monotonic() + 3.0     # 抓到一条后再多看 3s 确认无 say
                    if deadline and time.monotonic() > deadline:
                        break
                except asyncio.TimeoutError:
                    break
    says = [o for o in collected if o.get("type") == "say" and o.get("origin") == "proactive"]
    acts = [o for o in collected if o.get("type") == "action" and o.get("origin") == "proactive"]
    ok = len(says) == 0 and len(acts) >= 1
    return ok, f"主动动作={len(acts)} 主动说话={len(says)}(应 动作≥1 且 说话=0)"


async def s8_proactive_speech_on():
    # 主动说话【开】:窗口内应至少收到一条主动 say(真 LLM 生成,给足时间)。
    port = _next_port()
    got = None
    async with _mk_server(port, allow_speech=True, idle_threshold=0.25, idle_cooldown=0.0):
        async with _connect(port) as ws:
            await ws.send(json.dumps({"type": "hello"}))
            try:
                while True:
                    o = json.loads(await asyncio.wait_for(ws.recv(), 35.0))
                    if o.get("type") == "say" and o.get("origin") == "proactive":
                        got = o["text"]
                        break
            except asyncio.TimeoutError:
                pass
    return (got is not None), f"主动说话={got!r}(应非空)"


async def s9_listening_arbitration():
    # 倾听期主动被抑制:发 listening(短阈值+开说话)后,窗口内不应冒出主动 say;
    # 断因果——没有 P3a 的粘性抑制,主动会在 0.25s 后插话。
    port = _next_port()
    got_state = False
    proactive_says = 0
    async with _mk_server(port, allow_speech=True, idle_threshold=0.25, idle_cooldown=0.0):
        async with _connect(port) as ws:
            await ws.send(json.dumps({"type": "listening"}))
            end = time.monotonic() + 5.0                  # 倾听窗口内观察 5s
            while time.monotonic() < end:
                try:
                    o = json.loads(await asyncio.wait_for(ws.recv(), end - time.monotonic()))
                except asyncio.TimeoutError:
                    break
                if o.get("type") == "state" and o.get("phase") == "listening":
                    got_state = True
                if o.get("type") == "say" and o.get("origin") == "proactive":
                    proactive_says += 1
    ok = got_state and proactive_says == 0
    return ok, f"state(listening)={got_state} 倾听期主动说话={proactive_says}(应=0,窗口5s)"


SCENARIOS = [
    ("S1", "经文直查", s1_scripture_lookup),
    ("S2", "归一化(繁+中文数字)", s2_normalization),
    ("S3", "TTS 真出声", s3_tts_audio),
    ("S4", "短期记忆跨轮", s4_short_term_memory),
    ("S5", "长期记忆跨连接", s5_long_term_memory),
    ("S6", "STT 往返", s6_stt_roundtrip),
    ("S7", "主动说话【关】", s7_proactive_speech_off),
    ("S8", "主动说话【开】", s8_proactive_speech_on),
    ("S9", "倾听不插话(仲裁)", s9_listening_arbitration),
]


async def main():
    global E, VERSES
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", help="只跑某条,如 S3", default=None)
    args = ap.parse_args()

    print("载入索引(真栈)…", flush=True)
    E, VERSES = index.load_index()

    picked = [s for s in SCENARIOS if not args.only or s[0] == args.only.upper()]
    if not picked:
        print(f"没有场景 {args.only}"); return 2

    results = []
    for sid, name, fn in picked:
        t0 = time.monotonic()
        try:
            ok, detail = await fn()
        except Exception as e:
            ok, detail = False, f"异常:{type(e).__name__}: {e}"
        dt = time.monotonic() - t0
        tag = "SKIP" if ok is None else ("PASS" if ok else "FAIL")
        icon = "⚪" if ok is None else ("✅" if ok else "❌")
        print(f"{icon} {sid} {name:<18} [{tag}] {dt:5.1f}s  {detail}", flush=True)
        results.append((sid, ok))

    fails = [sid for sid, ok in results if ok is False]
    passed = sum(1 for _, ok in results if ok is True)
    skipped = sum(1 for _, ok in results if ok is None)
    print(f"\n汇总:{passed} 绿 / {len(fails)} 红 / {skipped} 跳过", flush=True)
    if fails:
        print(f"红:{', '.join(fails)}", flush=True)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
