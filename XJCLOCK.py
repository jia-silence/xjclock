#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""XJCLOCK (小鲸闹钟) — a big, live terminal clock by 小鲸 (XiaoJing).

Standard library only (Python 3.9+). Works on Windows, Linux and macOS.

Usage:
    XJCLOCK                                         # live clock; press a keyboard key or Ctrl+C to quit
    XJCLOCK --HELP                                  # show all options (--help works too)
    XJCLOCK --timezone                              # show the detected local timezone
    XJCLOCK --timezone "China Beijing"              # set the main clock timezone
    XJCLOCK --theme amber --12h --title "Hello"
    python XJCLOCK.py --once                        # print one frame (pipes / tests)
"""

from __future__ import annotations

import argparse
import math
import os
import re
import shutil
import signal
import sys
import time as _time
import unicodedata
from dataclasses import dataclass, field
from datetime import date, datetime, time as dtime, timedelta, timezone, tzinfo

VERSION = "3.3.0"

# 5 rows x 3 columns seven-segment glyphs ('█' filled block, ' ' empty)
GLYPHS: dict[str, tuple[str, str, str, str, str]] = {
    "0": ("███", "█ █", "█ █", "█ █", "███"),
    "1": ("  █", "  █", "  █", "  █", "  █"),
    "2": ("███", "  █", "███", "█  ", "███"),
    "3": ("███", "  █", "███", "  █", "███"),
    "4": ("█ █", "█ █", "███", "  █", "  █"),
    "5": ("███", "█  ", "███", "  █", "███"),
    "6": ("███", "█  ", "███", "█ █", "███"),
    "7": ("███", "  █", "  █", "  █", "  █"),
    "8": ("███", "█ █", "███", "█ █", "███"),
    "9": ("███", "█ █", "███", "  █", "███"),
    ":": ("   ", " █ ", "   ", " █ ", "   "),
    " ": ("   ", "   ", "   ", "   ", "   "),
}

WEEKDAYS_EN = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")
MONTHS_EN = ("January", "February", "March", "April", "May", "June",
             "July", "August", "September", "October", "November", "December")

# 256-color themes: rows = digit gradient top-to-bottom; accent/dim
THEMES: dict[str, dict] = {
    "ocean": {"rows": (117, 81, 75, 69, 63), "accent": 117, "dim": 245},
    "amber": {"rows": (229, 222, 214, 208, 202), "accent": 214, "dim": 246},
    "matrix": {"rows": (120, 82, 46, 40, 34), "accent": 46, "dim": 240},
    "candy": {"rows": (219, 213, 207, 201, 165), "accent": 213, "dim": 245},
    "mono": {"rows": (0, 0, 0, 0, 0), "accent": 0, "dim": 0},
}

ANSI_RE = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")

# Friendly "Country City" names for common IANA zones (English output).
CITY_LABELS: dict[str, str] = {
    "Asia/Shanghai": "China Beijing",
    "Asia/Chongqing": "China Chongqing",
    "Asia/Hong_Kong": "China Hong Kong",
    "Asia/Taipei": "China Taipei",
    "Asia/Tokyo": "Japan Tokyo",
    "Asia/Seoul": "South Korea Seoul",
    "Asia/Singapore": "Singapore Singapore",
    "Asia/Kolkata": "India New Delhi",
    "Asia/Dubai": "UAE Dubai",
    "Europe/London": "United Kingdom London",
    "Europe/Paris": "France Paris",
    "Europe/Berlin": "Germany Berlin",
    "America/Toronto": "Canada Toronto",
    "America/Ottawa": "Canada Ottawa",
    "America/New_York": "United States New York",
    "America/Chicago": "United States Chicago",
    "America/Denver": "United States Denver",
    "America/Edmonton": "Canada Edmonton",
    "America/Vancouver": "Canada Vancouver",
    "America/Los_Angeles": "United States Los Angeles",
    "Pacific/Auckland": "New Zealand Auckland",
    "Australia/Sydney": "Australia Sydney",
    "Australia/Melbourne": "Australia Melbourne",
    "UTC": "UTC",
    "GMT": "UTC",
}

# Built-in fallback zones for Windows when tzdata is not installed.
# Value: (standard offset in minutes, DST rule)
_FALLBACK_ZONES: dict[str, tuple[int, str | None]] = {
    "UTC": (0, None),
    "GMT": (0, None),
    "Etc/UTC": (0, None),
    "Asia/Shanghai": (480, None),
    "Asia/Chongqing": (480, None),
    "Asia/Hong_Kong": (480, None),
    "Asia/Taipei": (480, None),
    "Asia/Tokyo": (540, None),
    "Asia/Seoul": (540, None),
    "Asia/Singapore": (480, None),
    "Asia/Kolkata": (330, None),
    "Asia/Dubai": (240, None),
    "Europe/London": (0, "EU"),
    "Europe/Paris": (60, "EU"),
    "Europe/Berlin": (60, "EU"),
    "America/Toronto": (-300, "US"),
    "America/Ottawa": (-300, "US"),
    "America/New_York": (-300, "US"),
    "America/Chicago": (-360, "US"),
    "America/Denver": (-420, "US"),
    "America/Edmonton": (-420, "US"),
    "America/Vancouver": (-480, "US"),
    "America/Los_Angeles": (-480, "US"),
    "Australia/Sydney": (600, "AU"),
    "Australia/Melbourne": (600, "AU"),
}

# (IANA name, "Country City" label, country/region aliases, city aliases)
_ZONE_TABLE: list[tuple[str, str, tuple[str, ...], tuple[str, ...]]] = [
    ("Asia/Shanghai", "China Beijing", ("中国", "china", "prc"), ("北京", "beijing")),
    ("Asia/Shanghai", "China Shanghai", ("中国", "china", "prc"), ("上海", "shanghai")),
    ("Asia/Shanghai", "China Guangzhou", ("中国", "china", "prc"), ("广州", "guangzhou")),
    ("Asia/Shanghai", "China Shenzhen", ("中国", "china", "prc"), ("深圳", "shenzhen")),
    ("Asia/Shanghai", "China Chengdu", ("中国", "china", "prc"), ("成都", "chengdu")),
    ("Asia/Shanghai", "China Chongqing", ("中国", "china", "prc"), ("重庆", "chongqing")),
    ("Asia/Hong_Kong", "China Hong Kong", ("中国", "china", "prc"), ("香港", "hongkong")),
    ("Asia/Taipei", "China Taipei", ("中国", "china", "prc"), ("台北", "taipei")),
    ("Asia/Tokyo", "Japan Tokyo", ("日本", "japan"), ("东京", "tokyo")),
    ("Asia/Tokyo", "Japan Osaka", ("日本", "japan"), ("大阪", "osaka")),
    ("Asia/Seoul", "South Korea Seoul", ("韩国", "korea", "southkorea"), ("首尔", "seoul")),
    ("Asia/Singapore", "Singapore Singapore", ("新加坡", "singapore"), ("新加坡", "singapore")),
    ("Asia/Kolkata", "India New Delhi", ("印度", "india"), ("新德里", "newdelhi", "德里", "delhi")),
    ("Asia/Kolkata", "India Mumbai", ("印度", "india"), ("孟买", "mumbai")),
    ("Asia/Dubai", "UAE Dubai", ("阿联酋", "uae", "unitedarabemirates"), ("迪拜", "dubai")),
    ("America/Toronto", "Canada Toronto", ("加拿大", "canada"), ("多伦多", "toronto")),
    ("America/Toronto", "Canada Sudbury", ("加拿大", "canada"), ("萨德伯里", "sudbury", "greatersudbury")),
    ("America/Ottawa", "Canada Ottawa", ("加拿大", "canada"), ("渥太华", "ottawa")),
    ("America/Toronto", "Canada Montreal", ("加拿大", "canada"), ("蒙特利尔", "montreal")),
    ("America/Vancouver", "Canada Vancouver", ("加拿大", "canada"), ("温哥华", "vancouver")),
    ("America/Edmonton", "Canada Calgary", ("加拿大", "canada"), ("卡尔加里", "calgary")),
    ("America/Edmonton", "Canada Edmonton", ("加拿大", "canada"), ("埃德蒙顿", "edmonton")),
    ("America/New_York", "United States New York", ("美国", "usa", "unitedstates", "america"), ("纽约", "newyork")),
    ("America/New_York", "United States Washington", ("美国", "usa", "unitedstates", "america"), ("华盛顿", "washington")),
    ("America/New_York", "United States Boston", ("美国", "usa", "unitedstates", "america"), ("波士顿", "boston")),
    ("America/New_York", "United States Miami", ("美国", "usa", "unitedstates", "america"), ("迈阿密", "miami")),
    ("America/Chicago", "United States Chicago", ("美国", "usa", "unitedstates", "america"), ("芝加哥", "chicago")),
    ("America/Chicago", "United States Dallas", ("美国", "usa", "unitedstates", "america"), ("达拉斯", "dallas")),
    ("America/Chicago", "United States Houston", ("美国", "usa", "unitedstates", "america"), ("休斯顿", "houston")),
    ("America/Denver", "United States Denver", ("美国", "usa", "unitedstates", "america"), ("丹佛", "denver")),
    ("America/Los_Angeles", "United States Los Angeles", ("美国", "usa", "unitedstates", "america"), ("洛杉矶", "losangeles")),
    ("America/Los_Angeles", "United States San Francisco", ("美国", "usa", "unitedstates", "america"), ("旧金山", "sanfrancisco")),
    ("America/Los_Angeles", "United States Seattle", ("美国", "usa", "unitedstates", "america"), ("西雅图", "seattle")),
    ("America/Los_Angeles", "United States Las Vegas", ("美国", "usa", "unitedstates", "america"), ("拉斯维加斯", "lasvegas")),
    ("Europe/London", "United Kingdom London", ("英国", "uk", "unitedkingdom", "britain"), ("伦敦", "london")),
    ("Europe/Paris", "France Paris", ("法国", "france"), ("巴黎", "paris")),
    ("Europe/Berlin", "Germany Berlin", ("德国", "germany"), ("柏林", "berlin")),
    ("Australia/Sydney", "Australia Sydney", ("澳大利亚", "澳洲", "australia"), ("悉尼", "sydney")),
    ("Australia/Melbourne", "Australia Melbourne", ("澳大利亚", "澳洲", "australia"), ("墨尔本", "melbourne")),
]


def _norm_zone_key(text: str) -> str:
    return re.sub(r"[\s_\-/·,，.]+", "", text.strip().lower())


_ZONE_ALIASES: dict[str, tuple[str, str]] = {}
for _iana, _label, _countries, _cities in _ZONE_TABLE:
    # Using only a country picks the first city in the table as its representative.
    for _country in _countries:
        _ZONE_ALIASES.setdefault(_norm_zone_key(_country), (_iana, _label))
    for _name in _cities:
        _ZONE_ALIASES[_norm_zone_key(_name)] = (_iana, _label)
        for _country in _countries:
            _ZONE_ALIASES[_norm_zone_key(_country + _name)] = (_iana, _label)

# Windows timezone key -> country code -> (Country, City)
_WINDOWS_ZONE_CITIES: dict[str, dict[str, tuple[str, str]]] = {
    "Eastern Standard Time": {"CA": ("Canada", "Toronto"), "US": ("United States", "New York"),
                              "default": ("Canada", "Toronto")},
    "Central Standard Time": {"CA": ("Canada", "Winnipeg"), "US": ("United States", "Chicago"),
                              "default": ("United States", "Chicago")},
    "Mountain Standard Time": {"CA": ("Canada", "Edmonton"), "US": ("United States", "Denver"),
                               "default": ("United States", "Denver")},
    "Pacific Standard Time": {"CA": ("Canada", "Vancouver"), "US": ("United States", "Los Angeles"),
                              "default": ("United States", "Los Angeles")},
    "Atlantic Standard Time": {"CA": ("Canada", "Halifax"), "default": ("Canada", "Halifax")},
    "Newfoundland Standard Time": {"CA": ("Canada", "St. John's"), "default": ("Canada", "St. John's")},
    "China Standard Time": {"CN": ("China", "Beijing"), "HK": ("China", "Hong Kong"),
                            "TW": ("China", "Taipei"), "default": ("China", "Beijing")},
    "Tokyo Standard Time": {"JP": ("Japan", "Tokyo"), "default": ("Japan", "Tokyo")},
    "Korea Standard Time": {"KR": ("South Korea", "Seoul"), "default": ("South Korea", "Seoul")},
    "Singapore Standard Time": {"SG": ("Singapore", "Singapore"), "default": ("Singapore", "Singapore")},
    "India Standard Time": {"IN": ("India", "New Delhi"), "default": ("India", "New Delhi")},
    "Arabian Standard Time": {"AE": ("UAE", "Dubai"), "default": ("UAE", "Dubai")},
    "GMT Standard Time": {"GB": ("United Kingdom", "London"), "default": ("United Kingdom", "London")},
    "W. Europe Standard Time": {"DE": ("Germany", "Berlin"), "FR": ("France", "Paris"),
                                "default": ("Germany", "Berlin")},
    "Romance Standard Time": {"FR": ("France", "Paris"), "default": ("France", "Paris")},
    "AUS Eastern Standard Time": {"AU": ("Australia", "Sydney"), "default": ("Australia", "Sydney")},
    "New Zealand Standard Time": {"NZ": ("New Zealand", "Auckland"), "default": ("New Zealand", "Auckland")},
}

EXAMPLES = """\
Examples:
  XJCLOCK                                              # run the clock; press a key to close
  XJCLOCK --HELP                                       # list all options (--help also works)
  XJCLOCK --24h --theme amber --title "Study Time"    # 24-hour + amber theme + title
  XJCLOCK --12h --color always                         # 12-hour clock with ANSI colors
  XJCLOCK --timezone                                   # show the detected local timezone
  XJCLOCK --timezone "China Beijing"                   # show Beijing time in the main clock
  XJCLOCK --color never --once                         # one plain frame (no colors)
  XJCLOCK --timezone "Canada Toronto" --tz UTC         # main clock Toronto + extra UTC clock

In a terminal / PowerShell window XJCLOCK opens the live clock; press a keyboard key (or Ctrl+C) to close.
Mouse clicks and mouse movement do not close it.
--once prints one frame for pipes, screenshots and tests.
Running "python XJCLOCK.py ..." works the same if the launcher is not in PATH.
"""


# --------------------------------------------------------------------------- #
# Terminal and text width
# --------------------------------------------------------------------------- #

_CONSOLE_VT = False


def init_console() -> None:
    """Make Windows consoles / redirected output show █, °, Chinese and ANSI escapes properly.

    On Windows this also enables ENABLE_VIRTUAL_TERMINAL_PROCESSING on the stdout
    console and records whether that succeeded, so --color auto never leaks raw
    escape codes on a console that cannot interpret them.
    """
    global _CONSOLE_VT
    if os.name == "nt":
        try:
            import ctypes

            k32 = ctypes.windll.kernel32
            k32.SetConsoleOutputCP(65001)  # UTF-8
            k32.SetConsoleCP(65001)
            for handle_id in (-11, -12):  # STD_OUTPUT_HANDLE, STD_ERROR_HANDLE
                handle = k32.GetStdHandle(handle_id)
                mode = ctypes.c_uint32()
                if k32.GetConsoleMode(handle, ctypes.byref(mode)):
                    ok = k32.SetConsoleMode(handle, mode.value | 0x0004)  # enable VT escapes
                    if handle_id == -11 and ok:
                        try:
                            _CONSOLE_VT = bool(sys.stdout.isatty())
                        except Exception:
                            _CONSOLE_VT = False
        except Exception:
            pass
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass


def char_width(ch: str) -> int:
    if unicodedata.combining(ch):
        return 0
    return 2 if unicodedata.east_asian_width(ch) in ("W", "F") else 1


def visible_width(text: str) -> int:
    """Display width with ANSI escapes stripped (wide CJK chars count as 2)."""
    return sum(char_width(ch) for ch in ANSI_RE.sub("", text))


def truncate_visible(text: str, width: int) -> str:
    """Truncate by display width without cutting ANSI escapes; append reset when truncated."""
    if visible_width(text) <= width:
        return text
    out: list[str] = []
    used = 0
    i = 0
    n = len(text)
    had_ansi = False
    while i < n:
        if text[i] == "\x1b":
            m = ANSI_RE.match(text, i)
            if m:
                out.append(m.group(0))
                had_ansi = True
                i = m.end()
                continue
        ch = text[i]
        w = char_width(ch)
        if used + w > width:
            break
        out.append(ch)
        used += w
        i += 1
    if had_ansi:
        out.append("\x1b[0m")
    return "".join(out)


def center_line(text: str, width: int) -> str:
    w = visible_width(text)
    if w >= width:
        return text
    return " " * ((width - w) // 2) + text


class Painter:
    """Color text according to the theme; returns text unchanged when colors are off."""

    def __init__(self, enabled: bool, theme: dict):
        self.enabled = enabled
        self.t = theme

    def fg(self, text: str, code: int | None, bold: bool = False) -> str:
        if not self.enabled or not text or code is None:
            return text
        prefix = f"\x1b[38;5;{code}m" + ("\x1b[1m" if bold else "")
        return prefix + text + "\x1b[0m"


# --------------------------------------------------------------------------- #
# Timezones
# --------------------------------------------------------------------------- #

@dataclass
class ZoneSpec:
    name: str
    label: str
    tzinfo: tzinfo | None = None
    std_minutes: int = 0
    dst_rule: str | None = None

    def now(self, utc_now: datetime) -> datetime:
        if self.tzinfo is not None:
            return utc_now.astimezone(self.tzinfo)
        is_dst = self.dst_rule is not None and _is_dst(self.dst_rule, utc_now, self.std_minutes)
        minutes = self.std_minutes + (60 if is_dst else 0)
        return utc_now.astimezone(timezone(timedelta(minutes=minutes)))


def _nth_weekday(year: int, month: int, weekday: int, n: int) -> date:
    """n-th weekday of a month (Monday=0 ... Sunday=6)."""
    first = date(year, month, 1)
    day = 1 + (weekday - first.weekday()) % 7 + 7 * (n - 1)
    return date(year, month, day)


def _last_sunday(year: int, month: int) -> date:
    import calendar

    last_day = date(year, month, calendar.monthrange(year, month)[1])
    return last_day - timedelta(days=(last_day.weekday() - 6) % 7)


def _is_dst(rule: str, utc_now: datetime, std_minutes: int) -> bool:
    y = utc_now.year
    if rule == "AU":  # Southern hemisphere: first Sunday in Oct -> first Sunday in Apr
        start = (
            datetime.combine(_nth_weekday(y, 10, 6, 1), dtime(2, 0), tzinfo=timezone.utc)
            - timedelta(minutes=std_minutes)
        )
        end = (
            datetime.combine(_nth_weekday(y, 4, 6, 1), dtime(3, 0), tzinfo=timezone.utc)
            - timedelta(minutes=std_minutes + 60)
        )
        return utc_now >= start or utc_now < end
    if rule == "EU":
        start = datetime.combine(_last_sunday(y, 3), dtime(1, 0), tzinfo=timezone.utc)
        end = datetime.combine(_last_sunday(y, 10), dtime(1, 0), tzinfo=timezone.utc)
    else:  # "US": second Sunday in Mar 02:00 local -> first Sunday in Nov 02:00 local
        start = (
            datetime.combine(_nth_weekday(y, 3, 6, 2), dtime(2, 0), tzinfo=timezone.utc)
            - timedelta(minutes=std_minutes)
        )
        end = (
            datetime.combine(_nth_weekday(y, 11, 6, 1), dtime(2, 0), tzinfo=timezone.utc)
            - timedelta(minutes=std_minutes + 60)
        )
    return start <= utc_now < end


def resolve_zone(spec: str) -> ZoneSpec:
    key = spec.strip()
    if not key:
        raise ValueError("timezone cannot be empty")

    # Direct offsets: +08:00 / UTC+8 / GMT-05:30
    m = re.fullmatch(r"(?:UTC|GMT)?\s*([+-])\s*(\d{1,2})(?::?(\d{2}))?", key, re.IGNORECASE)
    if m:
        sign = -1 if m.group(1) == "-" else 1
        hours = int(m.group(2))
        minutes = int(m.group(3) or 0)
        if hours > 14 or minutes >= 60:
            raise ValueError(f"offset out of range: {spec!r}")
        total = sign * (hours * 60 + minutes)
        label = f"UTC{m.group(1)}{hours:02d}:{minutes:02d}"
        return ZoneSpec(name=key, label=label, tzinfo=timezone(timedelta(minutes=total)))

    # Prefer zoneinfo (Linux, macOS or Windows with tzdata installed)
    try:
        from zoneinfo import ZoneInfo

        return ZoneSpec(name=key, label=CITY_LABELS.get(key, key.split("/")[-1].replace("_", " ")),
                        tzinfo=ZoneInfo(key))
    except Exception:
        pass

    if key in _FALLBACK_ZONES:
        std, rule = _FALLBACK_ZONES[key]
        return ZoneSpec(name=key, label=CITY_LABELS.get(key, key), std_minutes=std, dst_rule=rule)

    # Country / city aliases ("China Beijing", "Beijing", "中国 北京", "Canada Toronto", ...)
    alias = _ZONE_ALIASES.get(_norm_zone_key(key))
    if alias is not None:
        iana, label = alias
        base = resolve_zone(iana)
        return ZoneSpec(name=base.name, label=label, tzinfo=base.tzinfo,
                        std_minutes=base.std_minutes, dst_rule=base.dst_rule)

    raise ValueError(
        f"unknown timezone: {spec!r} (use a country/city like \"China Beijing\" or \"Canada Toronto\", "
        "an IANA name like Asia/Shanghai, or an offset like +08:00; on Windows you can also "
        "pip install tzdata to unlock all timezones)"
    )


def _windows_country_code() -> str:
    if sys.platform != "win32":
        return ""
    try:
        import ctypes

        buf = ctypes.create_unicode_buffer(64)
        n = ctypes.windll.kernel32.GetUserDefaultGeoName(buf, 64)
        if n > 0 and buf.value:
            return buf.value.strip().upper()
    except Exception:
        pass
    return ""


def local_zone_label() -> str:
    """Country + city name for the Windows/system timezone (e.g. 'Canada Toronto')."""
    if sys.platform == "win32":
        try:
            import winreg

            with winreg.OpenKey(
                winreg.HKEY_LOCAL_MACHINE,
                r"SYSTEM\CurrentControlSet\Control\TimeZoneInformation",
            ) as key:
                tz_key = winreg.QueryValueEx(key, "TimeZoneKeyName")[0]
            if tz_key == "UTC":
                return "UTC"
            entry = _WINDOWS_ZONE_CITIES.get(tz_key)
            if entry:
                cc = _windows_country_code()
                pair = entry.get(cc) or entry.get("default")
                if pair:
                    country, city = pair
                    return f"{country} {city}".strip() if city else country
        except Exception:
            pass
    try:
        target = os.path.realpath("/etc/localtime")
        if "zoneinfo/" in target:
            iana = target.split("zoneinfo/", 1)[1]
            return CITY_LABELS.get(iana, iana)
    except Exception:
        pass
    return "Local Time"


def local_zone_details() -> list[str]:
    """Human-readable parts for the detected local timezone (used by bare --timezone)."""
    now = datetime.now().astimezone()
    parts = [local_zone_label()]
    tech = ""
    if sys.platform == "win32":
        try:
            import winreg

            with winreg.OpenKey(
                winreg.HKEY_LOCAL_MACHINE,
                r"SYSTEM\CurrentControlSet\Control\TimeZoneInformation",
            ) as key:
                tech = str(winreg.QueryValueEx(key, "TimeZoneKeyName")[0])
        except Exception:
            tech = ""
    else:
        try:
            target = os.path.realpath("/etc/localtime")
            if "zoneinfo/" in target:
                tech = target.split("zoneinfo/", 1)[1]
        except Exception:
            tech = ""
    if tech and tech != parts[0]:
        parts.append(tech)
    offset = now.strftime("%z")
    if offset:
        parts.append(f"UTC{offset[:3]}:{offset[3:]}")
    return parts


def print_local_timezone() -> int:
    print("Local timezone: " + "  ·  ".join(local_zone_details()))
    print('Change it with: XJCLOCK --timezone "China Beijing"   (or set a title/theme etc.)')
    return 0


# --------------------------------------------------------------------------- #
# Rendering
# --------------------------------------------------------------------------- #

def render_big(text: str, scale: int, painter: Painter) -> list[str]:
    """Render HH:MM:SS as 5 big rows, each colored with the theme gradient."""
    rows: list[str] = []
    for row in range(5):
        chunks: list[str] = []
        for ch in text:
            glyph = GLYPHS.get(ch, GLYPHS[" "])[row]
            chunks.append("".join(("█" * scale) if c == "█" else (" " * scale) for c in glyph))
        # Do not rstrip: keep every row the same width so centered rows align.
        line = " ".join(chunks)
        rows.append(painter.fg(line, painter.t["rows"][row]))
    return rows


def bar(filled: float, total: float, width: int, painter: Painter) -> str:
    if filled <= 0:
        n = 0
    elif filled >= total:
        n = width
    else:
        n = round(filled / total * width)
    return painter.fg("█" * n + "░" * (width - n), painter.t["accent"])


def wrap_segments(segments: list[str], width: int, sep: str = "  ·  ") -> list[str]:
    """Join info segments on as few lines as possible, wrapping when they do not fit."""
    sep_w = visible_width(sep)
    lines: list[str] = []
    cur = ""
    for seg in segments:
        if not cur:
            cur = seg
        elif visible_width(cur) + sep_w + visible_width(seg) <= width:
            cur += sep + seg
        else:
            lines.append(cur)
            cur = seg
    if cur:
        lines.append(cur)
    return lines


def progress_lines(local: datetime, width: int, painter: Painter) -> list[str]:
    sec = local.second
    minute = "Minute [" + bar(sec, 60, 24, painter) + f"] {sec:02d}/60"
    sec_of_day = local.hour * 3600 + local.minute * 60 + sec
    pct = int(sec_of_day * 100 / 86400)
    day = "Day [" + bar(sec_of_day, 86400, 14, painter) + f"] {pct}%"
    full = minute + "  ·  " + day
    if visible_width(full) <= width:
        return [full]
    # Narrow terminal: keep only the minute bar, shrinking the bar to fit.
    bw = max(4, min(24, width - 15))
    return ["Minute [" + bar(sec, 60, bw, painter) + f"] {sec:02d}/60"]


def zone_line(spec: ZoneSpec, utc_now: datetime, painter: Painter) -> str:
    dt = spec.now(utc_now)
    body = f"{dt:%m-%d %H:%M:%S}"
    if not spec.label:
        return body
    return painter.fg(spec.label, painter.t["accent"], bold=True) + "  " + body


def build_frame(cfg: "Config", width: int, height: int, live: bool, utc_now: datetime) -> list[str]:
    painter = cfg.painter
    if cfg.main_zone is not None:
        local = cfg.main_zone.now(utc_now)
        zone_name = cfg.main_zone.label
    else:
        local = utc_now.astimezone()
        zone_name = cfg.local_label or "Local Time"

    # Big digits (or compact one-line clock in narrow / short terminals)
    hour = local.hour
    ampm = ""
    if cfg.hour12:
        ampm = "AM" if hour < 12 else "PM"
        hour = hour % 12 or 12
    big_text = f"{hour:02d}:{local.minute:02d}:{local.second:02d}"
    use_block = width >= 31 and height >= 6
    if use_block:
        scale = min(cfg.scale, (width - 7) // 24)
        source = big_text if (not cfg.blink or local.second % 2 == 0) else big_text.replace(":", " ")
        big = [(line, True) for line in render_big(source, scale, painter)]
    else:
        plain = big_text + (f" {ampm}" if ampm else "")
        big = [(painter.fg(plain, painter.t["accent"], bold=True), True)]

    # Optional custom title
    header: list[tuple[str, bool]] = []
    if cfg.title:
        header = [(painter.fg(cfg.title, painter.t["accent"], bold=True), True), ("", True)]

    # Info segments
    date_line = (
        f"{WEEKDAYS_EN[local.weekday()]}, {MONTHS_EN[local.month - 1]} {local.day}, {local.year}"
    )
    if cfg.hour12:
        info_time = local.strftime("%I:%M:%S").lstrip("0") + " " + ampm
    else:
        info_time = local.strftime("%H:%M:%S")
    days_left = (date(local.year + 1, 1, 1) - local.date()).days
    segments = [
        f"{local.year:04d}-{local.month:02d}-{local.day:02d} {info_time}",
        zone_name,
        f"Week {local.isocalendar()[1]}",
        f"{days_left} days left in {local.year}",
    ]
    info_lines = wrap_segments(segments, max(10, width - 2))

    groups: list[tuple[str, list[tuple[str, bool]]]] = [
        ("date", [(date_line, True)]),
        ("info", [(line, True) for line in info_lines]),
    ]
    if cfg.zones:
        groups.append(("tz", [(zone_line(spec, utc_now, painter), True) for spec in cfg.zones]))
    groups.append(("progress", [(line, True) for line in progress_lines(local, width, painter)]))
    if live:
        groups.append(("hint", [(painter.fg("Press any keyboard key to quit", painter.t["dim"]), True)]))

    def assemble(
        head_lines: list[tuple[str, bool]],
    ) -> tuple[list[tuple[str, bool]], int] | None:
        fixed = head_lines + big
        if len(fixed) > height:
            return None
        avail = height - len(fixed)

        chosen: list[list[tuple[str, bool]]] = []
        used = 0
        for _name, glines in groups:
            if used + 1 + len(glines) <= avail:  # leave one blank line before each group
                chosen.append(glines)
                used += 1 + len(glines)
        lines = list(head_lines) + list(big)
        content = 0
        for glines in chosen:
            lines.append(("", True))
            lines.extend(glines)
            content += len(glines)
        return lines, content

    cand_head = assemble(header)
    cand_bare = assemble([]) if header else None
    if cand_head is None:
        lines = cand_bare[0] if cand_bare is not None else (big[:height] or big)
    elif cand_bare is not None and cand_bare[1] > cand_head[1]:
        lines = cand_bare[0]  # short terminal: prefer content when dropping the title fits more
    else:
        lines = cand_head[0]

    out: list[str] = []
    for text, centered in lines:
        t = truncate_visible(text, width)
        if centered and t:
            t = center_line(t, width)
        out.append(t)
    if live:
        pad = max(0, (height - len(out)) // 2)
        out = [""] * pad + out
    return out


# --------------------------------------------------------------------------- #
# Config and runtime
# --------------------------------------------------------------------------- #

@dataclass
class Config:
    scale: int = 2
    width: int | None = None
    height: int | None = None
    main_zone: ZoneSpec | None = None
    local_label: str = ""
    hour12: bool = False
    zones: list[ZoneSpec] = field(default_factory=list)
    theme: str = "ocean"
    blink: bool = False
    title: str = ""
    painter: Painter = field(default_factory=lambda: Painter(False, THEMES["mono"]))


def current_utc() -> datetime:
    return datetime.now(timezone.utc)


def terminal_size(cfg: Config) -> tuple[int, int]:
    base = shutil.get_terminal_size((80, 24))
    width = cfg.width if cfg.width is not None else base.columns
    height = cfg.height if cfg.height is not None else base.lines
    return max(10, width), max(3, height)


class KeyReader:
    """Non-blocking keyboard input in live mode: any keyboard key quits.

    On Windows we read console INPUT_RECORDs directly so mouse clicks / movement
    (MOUSE_EVENT) and other console events are ignored instead of being treated
    as a key press.  On Unix we read stdin in cbreak mode as before.
    """

    def __init__(self) -> None:
        self._win = None
        self._fd: int | None = None
        self._saved = None
        if os.name == "nt":
            try:
                self._init_windows_console()
            except Exception:
                self._win = None
        else:
            try:
                if sys.stdin.isatty():
                    import termios
                    import tty

                    self._fd = sys.stdin.fileno()
                    self._saved = termios.tcgetattr(self._fd)
                    tty.setcbreak(self._fd)
            except Exception:
                self._fd = None
                self._saved = None

    def _init_windows_console(self) -> None:
        import ctypes
        from ctypes import wintypes

        class KEY_EVENT_RECORD(ctypes.Structure):
            _fields_ = [
                ("bKeyDown", wintypes.BOOL),
                ("wRepeatCount", wintypes.WORD),
                ("wVirtualKeyCode", wintypes.WORD),
                ("wVirtualScanCode", wintypes.WORD),
                ("uChar", wintypes.WCHAR),
                ("dwControlKeyState", wintypes.DWORD),
            ]

        class EVENT_UNION(ctypes.Union):
            _fields_ = [("KeyEvent", KEY_EVENT_RECORD), ("_pad", ctypes.c_byte * 16)]

        class INPUT_RECORD(ctypes.Structure):
            _fields_ = [("EventType", wintypes.WORD), ("Event", EVENT_UNION)]

        k32 = ctypes.WinDLL("kernel32", use_last_error=True)
        k32.GetStdHandle.argtypes = [wintypes.DWORD]
        k32.GetStdHandle.restype = wintypes.HANDLE
        k32.GetConsoleMode.argtypes = [wintypes.HANDLE, ctypes.POINTER(wintypes.DWORD)]
        k32.GetConsoleMode.restype = wintypes.BOOL
        k32.GetNumberOfConsoleInputEvents.argtypes = [wintypes.HANDLE, ctypes.POINTER(wintypes.DWORD)]
        k32.GetNumberOfConsoleInputEvents.restype = wintypes.BOOL
        k32.ReadConsoleInputW.argtypes = [
            wintypes.HANDLE,
            ctypes.POINTER(INPUT_RECORD),
            wintypes.DWORD,
            ctypes.POINTER(wintypes.DWORD),
        ]
        k32.ReadConsoleInputW.restype = wintypes.BOOL

        handle = k32.GetStdHandle(wintypes.DWORD(-10 & 0xFFFFFFFF))  # STD_INPUT_HANDLE
        if not handle or handle == wintypes.HANDLE(-1).value:
            return
        mode = wintypes.DWORD()
        if not k32.GetConsoleMode(handle, ctypes.byref(mode)):
            return
        self._win = (k32, handle, INPUT_RECORD)

    def poll(self) -> str:
        if self._win is not None:
            try:
                import ctypes
                from ctypes import wintypes

                k32, handle, INPUT_RECORD = self._win
                record = INPUT_RECORD()
                read = wintypes.DWORD(0)
                while True:
                    pending = wintypes.DWORD(0)
                    if not k32.GetNumberOfConsoleInputEvents(handle, ctypes.byref(pending)):
                        return ""
                    if pending.value == 0:
                        return ""
                    if not k32.ReadConsoleInputW(handle, ctypes.byref(record), 1, ctypes.byref(read)):
                        return ""
                    if read.value == 0:
                        return ""
                    if record.EventType != 1:  # KEY_EVENT only; ignore mouse/window/focus/menu
                        continue
                    key = record.Event.KeyEvent
                    if not key.bKeyDown:
                        continue
                    # Ignore lone Shift/Ctrl/Alt/Win presses; they are not "a key" for quitting.
                    if key.wVirtualKeyCode in (0x10, 0x11, 0x12, 0x5B, 0x5C, 0xA0, 0xA1, 0xA2, 0xA3, 0xA4, 0xA5):
                        continue
                    return "key"
            except Exception:
                return ""
        if self._fd is None:
            return ""
        try:
            import select

            r, _, _ = select.select([sys.stdin], [], [], 0)
            if r:
                data = os.read(self._fd, 1)
                if data:
                    return data.decode("utf-8", "ignore")
        except Exception:
            pass
        return ""

    def close(self) -> None:
        if self._fd is not None and self._saved is not None:
            try:
                import termios

                termios.tcsetattr(self._fd, termios.TCSADRAIN, self._saved)
            except Exception:
                pass
        self._fd = None
        self._saved = None


def print_once(cfg: Config) -> int:
    width, height = terminal_size(cfg)
    frame = build_frame(cfg, width, height, live=False, utc_now=current_utc())
    sys.stdout.write("\n".join(frame) + "\n")
    sys.stdout.flush()
    return 0


def _raise_keyboard_interrupt(_signum, _frame) -> None:
    raise KeyboardInterrupt


def live(cfg: Config) -> int:
    """XJCLOCK live mode: refresh on the alternate screen (like vim/less); any key exits."""
    out = sys.stdout
    hide, show = "\x1b[?25l", "\x1b[?25h"
    enter_alt, exit_alt = "\x1b[?1049h", "\x1b[?1049l"
    for name in ("SIGTERM", "SIGBREAK"):
        sig = getattr(signal, name, None)
        if sig is not None:
            try:
                signal.signal(sig, _raise_keyboard_interrupt)
            except Exception:
                pass

    keys = KeyReader()
    out.write(enter_alt + hide + "\x1b[H\x1b[2J")
    out.flush()
    last_size: tuple[int, int] | None = None
    next_draw = 0.0
    try:
        while True:
            size = terminal_size(cfg)
            now_wall = _time.time()
            if size != last_size or now_wall >= next_draw:
                utc_now = current_utc()
                frame = build_frame(cfg, size[0], size[1], live=True, utc_now=utc_now)
                buf = ["\x1b[H"]
                last = len(frame) - 1
                for i, line in enumerate(frame):
                    buf.append(line)
                    buf.append("\x1b[K")
                    if i != last:
                        buf.append("\r\n")
                buf.append("\x1b[J")
                out.write("".join(buf))
                out.flush()
                last_size = size
                # Align to the next whole second so the seconds digit does not drift.
                next_draw = math.floor(_time.time()) + 1.0

            key = keys.poll()
            if key:
                break
            remain = next_draw - _time.time()
            if remain > 0:
                _time.sleep(min(0.04, remain))
    except KeyboardInterrupt:
        pass
    finally:
        try:
            keys.close()
        finally:
            out.write("\x1b[0m" + show + exit_alt)
            out.flush()
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="XJCLOCK",
        description="XJCLOCK (小鲸闹钟) — a big-digit live terminal clock by 小鲸 (XiaoJing): "
                    "themes, world clocks and progress bars.",
        epilog=EXAMPLES,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    clock = parser.add_argument_group("Clock options")
    hours = clock.add_mutually_exclusive_group()
    hours.add_argument("--12h", dest="hour12", action="store_true",
                       help="12-hour clock (shows AM/PM)")
    hours.add_argument("--24h", dest="hour12", action="store_false",
                       help="24-hour clock (default)")
    parser.set_defaults(hour12=False)
    clock.add_argument(
        "--timezone", nargs="?", const="", default=None, metavar="ZONE",
        help="used without a value: show the detected local timezone; "
             "with a value: set the main clock timezone, e.g. "
             "\"China Beijing\", \"Canada Toronto\", \"Canada Sudbury\", "
             "an IANA name like Asia/Shanghai, or an offset like +08:00",
    )
    clock.add_argument("--tz", action="append", default=[], metavar="ZONE",
                       help="add an extra world clock (repeatable): country/city, IANA name or offset")
    clock.add_argument("--theme", default="ocean", choices=tuple(THEMES),
                       help="color theme (default: ocean)")
    clock.add_argument("--color", default="auto", choices=("auto", "always", "never"),
                       help="control ANSI colors: auto (default; only in a compatible terminal), "
                            "always (force colors), never (plain text)")
    clock.add_argument("--title", default="", metavar="TEXT",
                       help="optional title shown above the clock, e.g. --title \"Study Time\" "
                            "(default: no title)")
    clock.add_argument("--blink", action="store_true", help="blink the colon every second")

    extra = parser.add_argument_group("Display / testing options")
    extra.add_argument("--once", action="store_true",
                       help="print one frame and exit (pipes / screenshots / tests)")
    extra.add_argument("--scale", type=int, default=2, choices=(1, 2, 3),
                       help="big digit width multiplier (default: 2; shrinks automatically if needed)")
    extra.add_argument("--width", type=int, default=None, metavar="N",
                       help="override terminal width (testing)")
    extra.add_argument("--height", type=int, default=None, metavar="N",
                       help="override terminal height (testing)")
    extra.add_argument("--version", action="version", version=f"%(prog)s {VERSION}")
    return parser


def main(argv: list[str] | None = None) -> int:
    init_console()
    if argv is None:
        argv = sys.argv[1:]
    # Case-insensitive --help, so --HELP works on every platform.
    argv = ["--help" if str(arg).lower() == "--help" else arg for arg in argv]
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.timezone == "":
        return print_local_timezone()

    if args.width is not None and args.width < 10:
        parser.error("--width must be at least 10")
    if args.height is not None and args.height < 3:
        parser.error("--height must be at least 3")

    try:
        main_zone = resolve_zone(args.timezone) if args.timezone else None
        zones = [resolve_zone(z) for z in args.tz]
    except ValueError as exc:
        parser.error(str(exc))

    is_tty = sys.stdout.isatty()
    if args.color == "always":
        color_on = True
    elif args.color == "never":
        color_on = False
    else:
        term_ok = os.environ.get("TERM", "") != "dumb"
        if is_tty and not os.environ.get("NO_COLOR") and term_ok:
            # On Windows, only enable auto colors after VT processing was accepted.
            color_on = _CONSOLE_VT if os.name == "nt" else True
        else:
            color_on = False
    painter = Painter(enabled=color_on and args.theme != "mono", theme=THEMES[args.theme])

    cfg = Config(
        scale=args.scale,
        width=args.width,
        height=args.height,
        main_zone=main_zone,
        local_label=local_zone_label(),
        hour12=args.hour12,
        zones=zones,
        theme=args.theme,
        blink=args.blink,
        title=args.title,
        painter=painter,
    )

    if args.once or not is_tty:
        return print_once(cfg)
    return live(cfg)


if __name__ == "__main__":
    sys.exit(main())
