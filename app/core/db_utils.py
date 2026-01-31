"""
DB 저장용 유틸: 날짜 변환(UTC), dedup_key 생성
"""
import hashlib
from datetime import datetime, timezone
from typing import Any

try:
    from dateutil import parser as date_parser
except ImportError:
    date_parser = None


def to_utc(dt_str: str | None) -> datetime | None:
    """
    문자열 날짜를 UTC datetime으로 변환.
    - ISO 8601 ("2025-12-23T23:59:00+09:00") 지원
    - LMS 형식 ("25-12-10 15:05", "12-01") 지원
    """
    if not dt_str or not isinstance(dt_str, str):
        return None
    s = dt_str.strip()
    if not s:
        return None
    try:
        if "T" in s and "+" in s:
            dt = date_parser.isoparse(s) if date_parser else datetime.fromisoformat(s.replace("Z", "+00:00"))
        elif " " in s and ":" in s:
            # "25-12-10 15:05" 또는 "2025-12-10 15:05"
            date_part, time_part = s.split(" ", 1)
            parts = date_part.split("-")
            if len(parts) == 3:
                y, m, d = parts
                if len(y) == 2:
                    y = f"20{y}"
                t_part = time_part if ":" in time_part else f"{time_part}:00"
                if t_part.count(":") == 1:
                    t_part = t_part + ":00"
                dt = datetime.fromisoformat(f"{y}-{m}-{d}T{t_part}+09:00")
            else:
                dt = date_parser.parse(s) if date_parser else None
        elif "-" in s and len(s) <= 5:
            # "12-01" → 올해 12-01 00:00 KST → UTC
            m, d = s.split("-")
            y = str(datetime.now().year)
            dt = datetime.fromisoformat(f"{y}-{m}-{d}T00:00:00+09:00")
        else:
            dt = date_parser.parse(s) if date_parser else datetime.fromisoformat(s)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc)
    except Exception:
        return None


def make_dedup_key(student_id: str, course_id: str, item: dict[str, Any]) -> str:
    """중복 방지용 고유 키 (SHA1)"""
    raw = "|".join([
        student_id,
        course_id,
        item.get("item_type", ""),
        item.get("url", "") or item.get("title", ""),
    ])
    return hashlib.sha1(raw.encode("utf-8")).hexdigest()
