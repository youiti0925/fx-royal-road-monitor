"""時計。引数はすべて UTC の epoch 秒。現地時刻は zoneinfo から計算する (固定の時差を足さない)。"""

from __future__ import annotations

from datetime import date, datetime, time, timedelta, timezone
from typing import Literal
from zoneinfo import ZoneInfo

NY = ZoneInfo("America/New_York")
LONDON = ZoneInfo("Europe/London")
TOKYO = ZoneInfo("Asia/Tokyo")
UTC = timezone.utc

_H4 = 14400


def local_dt(t_utc: int, tz: ZoneInfo) -> datetime:
    return datetime.fromtimestamp(int(t_utc), tz)


def ny_date(t_utc: int) -> date:
    return local_dt(t_utc, NY).date()


def _ny_at(d: date, hour: int, minute: int = 0) -> int:
    return int(datetime.combine(d, time(hour, minute), tzinfo=NY).timestamp())


def trading_day_start(t_utc: int) -> int:
    """t 以前で最も近い NY 17:00。"""
    d = local_dt(t_utc, NY).date()
    c = _ny_at(d, 17)
    if c > t_utc:
        c = _ny_at(d - timedelta(days=1), 17)
    return c


def next_ny_17(start_utc: int) -> int:
    """start の NY 暦日 + 1 日の 17:00 (NY)。"""
    return _ny_at(ny_date(start_utc) + timedelta(days=1), 17)


def trading_week_start(t_utc: int) -> int:
    """t 以前で最も近い NY 日曜 17:00。"""
    d = ny_date(trading_day_start(t_utc))
    while d.weekday() != 6:
        d -= timedelta(days=1)
    return _ny_at(d, 17)


def friday_cutoff(t_utc: int) -> int:
    """その取引週の金曜 16:55 (NY)。"""
    return _ny_at(ny_date(trading_week_start(t_utc)) + timedelta(days=5), 16, 55)


def _minute_of_day(d: datetime) -> int:
    return d.hour * 60 + d.minute


def session_label(t_utc: int) -> Literal["OVERLAP", "LONDON", "NY", "TOKYO", "OFF"]:
    london = 8 * 60 <= _minute_of_day(local_dt(t_utc, LONDON)) < 16 * 60 + 30
    new_york = 8 * 60 <= _minute_of_day(local_dt(t_utc, NY)) < 17 * 60
    if london and new_york:
        return "OVERLAP"
    if london:
        return "LONDON"
    if new_york:
        return "NY"
    if 9 * 60 <= _minute_of_day(local_dt(t_utc, TOKYO)) < 15 * 60:
        return "TOKYO"
    return "OFF"


def _near(t_utc: int, tz: ZoneInfo, hour: int, minute: int, half_width_s: int) -> bool:
    d = local_dt(t_utc, tz).date()
    center = int(datetime.combine(d, time(hour, minute), tzinfo=tz).timestamp())
    return abs(int(t_utc) - center) <= half_width_s


def fix_window(t_utc: int) -> Literal["LONDON_FIX", "NY_CUT", "TOKYO_FIX", "NONE"]:
    if _near(t_utc, LONDON, 16, 0, 15 * 60):
        return "LONDON_FIX"
    if _near(t_utc, NY, 10, 0, 15 * 60):
        return "NY_CUT"
    if _near(t_utc, TOKYO, 9, 55, 10 * 60):
        return "TOKYO_FIX"
    return "NONE"


def is_rollover(t_utc: int) -> bool:
    """NY 16:45 <= 時刻 < 18:15。"""
    return 16 * 60 + 45 <= _minute_of_day(local_dt(t_utc, NY)) < 18 * 60 + 15


def is_week_edge(t_utc: int) -> bool:
    """週の端 (NY 時計で金曜 15:00 以降、土曜、日曜 19:00 より前)。閉場時間も True。"""
    d = local_dt(t_utc, NY)
    wd = d.weekday()
    if wd == 4:
        return d.hour >= 15
    if wd == 5:
        return True
    if wd == 6:
        return d.hour < 19
    return False


def week_open_hours(t_utc: int, hours: int = 6) -> bool:
    return t_utc - trading_week_start(t_utc) < hours * 3600


def week_close_hours(t_utc: int, hours: int = 6) -> bool:
    """金曜 17:00 (NY) までの残りが hours 以内。"""
    remain = friday_cutoff(t_utc) + 300 - t_utc
    return 0 <= remain <= hours * 3600


def is_month_end(t_utc: int) -> bool:
    """その月の最後の 2 営業日 (月〜金。祝日は見ない)。"""
    d = ny_date(t_utc)
    if d.weekday() >= 5:
        return False
    later = 0
    x = d + timedelta(days=1)
    while x.month == d.month:
        if x.weekday() < 5:
            later += 1
        x += timedelta(days=1)
    return later < 2


def _thanksgiving(year: int) -> date:
    first = date(year, 11, 1)
    return first + timedelta(days=(3 - first.weekday()) % 7 + 21)


def fixed_thin_day(t_utc: int) -> bool:
    d = ny_date(t_utc)
    if (d.month == 12 and d.day >= 24) or (d.month == 1 and d.day <= 2):
        return True
    return d == _thanksgiving(d.year)


def d1_bucket(t_utc: int) -> tuple[int, int]:
    """日足の (start, end)。金曜 17:00 以降と日曜の足は日曜 17:00 始まりの日に入る。"""
    s = trading_day_start(t_utc)
    d = ny_date(s)
    if d.weekday() == 4:
        s = _ny_at(d + timedelta(days=2), 17)
    elif d.weekday() == 5:
        s = _ny_at(d + timedelta(days=1), 17)
    return s, next_ny_17(s)


def h4_bucket(t_utc: int) -> tuple[int, int]:
    """NY 17:00 起点の 4 時間足。最後の 1 本は次の NY 17:00 で終わる。"""
    s = trading_day_start(t_utc)
    e_day = next_ny_17(s)
    j = min((int(t_utc) - s) // _H4, 5)
    start = s + j * _H4
    end = e_day if j == 5 else min(s + (j + 1) * _H4, e_day)
    return start, end


def w1_bucket(t_utc: int) -> tuple[int, int]:
    s = trading_week_start(t_utc)
    return s, _ny_at(ny_date(s) + timedelta(days=7), 17)
