# 真实世界感知(天气)。开关 WORLD_SENSE,默认【关】(纯本地,不联网、不用第三方 API)。
# 只有显式打开,才拉真实天气注入上下文;关着时返回 None → 接地纪律确保不瞎编天气。
import json, os, urllib.request

_WCODE = {
    0: "晴", 1: "多云", 2: "多云", 3: "阴", 45: "雾", 48: "雾",
    51: "小雨", 53: "小雨", 55: "雨", 61: "雨", 63: "雨", 65: "大雨",
    71: "雪", 73: "雪", 75: "大雪", 80: "阵雨", 81: "阵雨", 82: "暴雨",
    95: "雷雨", 96: "雷雨", 99: "雷雨",
}


def enabled():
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
