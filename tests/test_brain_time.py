import datetime
from scripturelamb.brain import timectx


def test_periods_by_hour():
    def period(h):
        now = datetime.datetime(2026, 8, 27, h, 0)
        return timectx.now_context(now)

    assert "深夜" in period(2)
    assert "早上" in period(7)
    assert "中午" in period(12)
    assert "下午" in period(15)
    assert "晚上" in period(20)


def test_includes_date_and_weekday():
    now = datetime.datetime(2026, 8, 27, 20, 0)   # 2026-08-27 是周四
    s = timectx.now_context(now)
    assert "2026" in s and "8" in s and "27" in s
    assert "周四" in s


def test_default_now_runs():
    # 不传 now 时用当前时间,不报错、非空
    assert isinstance(timectx.now_context(), str) and timectx.now_context()
