# 真实世界感知。开关 WORLD_SENSE,默认【关】(纯本地,不联网)。
# 天气:注入上下文的环境信息(now_weather)。搜索:LLM 工具调用「查任何事」(web_search)。
# 大脑本体仍本地,只这两步的数据抓取联网(opt-in)。关着时不碰网络、接地纪律确保不瞎编。
import html as _html, json, os, re, urllib.parse, urllib.request

# 搜索后端:bing(默认=本地区域自适应搜索,无 key 无服务器,直连优先、墙内自动试代理)
#          / service(填 SEARCH_SERVICE_URL 走自建 Worker)/ tavily(填 TAVILY_API_KEY)
SEARCH_BACKEND = os.environ.get("SEARCH_BACKEND", "bing")
SEARCH_SERVICE_URL = os.environ.get("SEARCH_SERVICE_URL", "")   # 可选:自建搜索服务地址
TAVILY_API_KEY = os.environ.get("TAVILY_API_KEY", "")
_NOTIFIER = {"fn": None}                                        # 搜索时通知前端"正在搜索"(#9)


def set_search_notifier(fn):
    _NOTIFIER["fn"] = fn
# ⚠️实测:cn.bing.com + 简陋 header 会触发反爬,回退成"字典"垃圾结果;
# 必须用 www.bing.com + 类浏览器完整 header(Chrome UA + Accept-Language + Cookie)才拿到真结果。
_UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
       "(KHTML, like Gecko) Chrome/120.0 Safari/537.36")
_HEADERS = {"User-Agent": _UA, "Accept": "text/html,application/xhtml+xml",
            "Accept-Language": "en-US,en;q=0.9"}   # en-US 市场,避开 cn.bing 的中文字典劫持
# 墙内用户常见的本地代理端口(Clash 7897/7890、V2Ray/socks 1087…)。区域自适应时逐个试。
_PROXY_PORTS = [p for p in os.environ.get("SEARCH_PROXY_PORTS", "7897,7890,1087,10809,1080").split(",") if p]

_WCODE = {
    0: "晴", 1: "多云", 2: "多云", 3: "阴", 45: "雾", 48: "雾",
    51: "小雨", 53: "小雨", 55: "雨", 61: "雨", 63: "雨", 65: "大雨",
    71: "雪", 73: "雪", 75: "大雪", 80: "阵雨", 81: "阵雨", 82: "暴雨",
    95: "雷雨", 96: "雷雨", 99: "雷雨",
}


_RUNTIME = {"on": None}          # 运行时覆盖:None=用 env;True/False=页面实时改(热更新)


def set_runtime(on):
    _RUNTIME["on"] = None if on is None else bool(on)


def enabled():
    if _RUNTIME["on"] is not None:               # 页面设过 → 以运行时为准
        return _RUNTIME["on"]
    return os.environ.get("WORLD_SENSE", "0").lower() in ("1", "true", "on", "yes")


def _fetch_open_meteo():
    lat, lon = os.environ.get("WORLD_LAT"), os.environ.get("WORLD_LON")
    if not lat or not lon:
        return None
    url = (f"https://api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lon}"
           "&current=temperature_2m,weather_code")
    with urllib.request.urlopen(url, timeout=8) as r:
        d = json.loads(r.read().decode("utf-8"))
    cur = d.get("current", {})
    desc = _WCODE.get(cur.get("weather_code"), "")
    temp = cur.get("temperature_2m")
    if desc and temp is not None:
        return f"{desc} {round(temp)}°C"
    return None


def now_weather(fetch=None):
    # 关着 → None(连网络都不碰);开着 → 拉真数据,失败也 None(绝不编造)。
    if not enabled():
        return None
    fetch = fetch or _fetch_open_meteo
    try:
        return fetch()
    except Exception:
        return None


# ---- 上网搜索(LLM 工具调用「查任何事」)----

def tools_enabled():
    return enabled()                                   # 与天气同一个 WORLD_SENSE 开关


# Bing 对某些中文词(如"标普500"里的"标")会劫持成"字典/单字"结果 → 过滤掉最明显的字典垃圾。
_JUNK_TITLE = ("汉典", "汉语国学", "的拼音", "字的意思", "笔顺", "部首", "组词", "的解释", "字的意思")


def _parse_bing(raw, k=4):
    # 纯函数:Bing 搜索结果 HTML → [(标题, 片段)]。抽出可单测,不联网。过滤字典劫持垃圾。
    def strip(s):
        return re.sub(r"\s+", " ", _html.unescape(re.sub(r"<[^>]+>", " ", s))).strip()
    out = []
    for b in re.split(r'<li class="b_algo"', raw)[1:]:
        t = re.search(r"<h2[^>]*>(.*?)</h2>", b, re.S)
        if not (t and strip(t.group(1))):
            continue
        title = strip(t.group(1))
        if any(j in title for j in _JUNK_TITLE):
            continue                                    # 丢弃字典劫持结果
        c = (re.search(r'<div class="b_caption[^"]*"[^>]*>(.*?)</div>\s*</div>', b, re.S)
             or re.search(r'b_caption[^>]*>(.*?)</li>', b + "</li>", re.S))
        out.append((title, strip(c.group(1))[:200] if c else ""))
        if len(out) >= k:
            break
    return out


def _bing_fetch(opener, query, k):
    # 单次抓取(给定通道)。setmkt=en-US 走国际市场,避开 cn.bing 的中文字典劫持。抽出可单测。
    url = "https://www.bing.com/search?setmkt=en-US&q=" + urllib.parse.quote(query)
    req = urllib.request.Request(url, headers=_HEADERS)
    raw = opener.open(req, timeout=12).read().decode("utf-8", "ignore")
    return _parse_bing(raw, k)


def _bing_openers():
    # 区域自适应抓取通道,按序:
    #   1) 默认 opener —— 美区/开放网络直连即好;环境设了 HTTP(S)_PROXY 也自动跟随。
    #   2) 墙内常见本地代理端口(Clash 7897/7890、V2Ray 1087…)—— 有代理的墙内用户自动走通。
    # 墙内完全无代理者:所有通道都够不到国际 Bing → 空 → web_search 老实说"没查到"(GFW 硬限,非 bug)。
    openers = [urllib.request.build_opener()]
    for port in _PROXY_PORTS:
        p = "http://127.0.0.1:" + port.strip()
        openers.append(urllib.request.build_opener(
            urllib.request.ProxyHandler({"http": p, "https": p})))
    return openers


def _bing(query, k=4):
    # 本地区域自适应搜索:无 key、无中心服务。逐通道试,取第一个有结果的。
    for opener in _bing_openers():
        try:
            r = _bing_fetch(opener, query, k)
            if r:
                return r
        except Exception:
            continue
    return []


def _service(query, k=4):
    # 调你自建的免费搜索服务(Cloudflare Worker,墙外跑真搜索,返回干净 JSON:{results:[{title,snippet}]})。
    base = os.environ.get("SEARCH_SERVICE_URL", SEARCH_SERVICE_URL).rstrip("/")
    url = base + "/?q=" + urllib.parse.quote(query) + "&k=" + str(k)
    req = urllib.request.Request(url, headers={"User-Agent": _UA})
    data = json.loads(urllib.request.urlopen(req, timeout=15).read().decode("utf-8", "ignore"))
    out = []
    for r in data.get("results", [])[:k]:
        out.append((r.get("title", ""), (r.get("snippet") or r.get("content") or "")[:200]))
    return out


def _tavily(query, k=4):
    # 备用:Tavily keyed API(填 TAVILY_API_KEY)。干净 JSON。未真跑,填 key 即用。
    payload = json.dumps({"api_key": os.environ.get("TAVILY_API_KEY", TAVILY_API_KEY),
                          "query": query, "max_results": k}).encode("utf-8")
    req = urllib.request.Request("https://api.tavily.com/search", data=payload,
                                 headers={"Content-Type": "application/json"})
    data = json.loads(urllib.request.urlopen(req, timeout=15).read().decode("utf-8", "ignore"))
    return [(r.get("title", ""), (r.get("content") or "")[:200]) for r in data.get("results", [])[:k]]


def _run_backend(query, k, backend):
    # 选后端:service 有 URL 才用、tavily 有 key 才用,否则本地 bing 兜底(有结果总比没有强)。
    if backend == "service" and os.environ.get("SEARCH_SERVICE_URL", SEARCH_SERVICE_URL):
        return _service(query, k)
    if backend == "tavily" and os.environ.get("TAVILY_API_KEY", TAVILY_API_KEY):
        return _tavily(query, k)
    return _bing(query, k)


def web_search(query, k=4, backend=None):
    # 上网搜索 → 给模型读的文本片段串。失败/无结果 → 老实说没查到(绝不编)。可插拔后端。
    backend = backend or os.environ.get("SEARCH_BACKEND", SEARCH_BACKEND)
    if _NOTIFIER["fn"]:
        try:
            _NOTIFIER["fn"](query)                       # 通知前端:正在搜索这个词(#9)
        except Exception:
            pass
    try:
        results = _run_backend(query, k, backend)
    except Exception:
        results = []
    if not results:
        return f"(没有查到关于「{query}」的结果)"
    return "\n".join(f"- {t}:{s}" if s else f"- {t}" for t, s in results)


# 给 LLM 的工具声明(Ollama /api/chat tools 格式)
WEB_SEARCH_TOOL = {
    "type": "function",
    "function": {
        "name": "web_search",
        "description": "上网搜索任何实时/外部信息(天气、股指、新闻、事实等)。"
                       "需要最新数据、或你不确定、或用户问外部世界时,调用它。",
        "parameters": {
            "type": "object",
            "properties": {"query": {"type": "string", "description": "搜索关键词"}},
            "required": ["query"],
        },
    },
}


def run_tool(name, args):
    # 分发工具调用(目前只 web_search)。
    if name == "web_search":
        return web_search((args or {}).get("query", ""))
    return f"(未知工具 {name})"
