# 时间感(L0):把当前时间变成给大脑用的一句话。纯函数,now 可注入以便测试。
import datetime

_WEEKDAYS = ["周一", "周二", "周三", "周四", "周五", "周六", "周日"]


def _period(hour):
    if hour < 5:
        return "深夜"
    if hour < 8:
        return "早上"
    if hour < 11:
        return "上午"
    if hour < 13:
        return "中午"
    if hour < 18:
        return "下午"
    if hour < 23:
        return "晚上"
    return "深夜"


def now_context(now=None):
    now = now or datetime.datetime.now()
    return (f"当前:{now.year}年{now.month}月{now.day}日 "
            f"{_WEEKDAYS[now.weekday()]} {_period(now.hour)}")
