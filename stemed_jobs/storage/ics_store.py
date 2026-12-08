"""feeds/deadlines.ics: application deadlines of the jobs on the board, as an all-day calendar.

Only jobs the page lists (board_entry) with a stated deadline that has not passed are included.
STEMEd+ Deadlines combines this calendar with the other boards' deadline calendars.
"""
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Iterable, List, Optional

from stemed_jobs.models import Job
from stemed_jobs.storage.board_store import board_entry

CALENDAR_NAME = "STEMEd+ Jobs deadlines"
CALENDAR_ABOUT = ("Application deadlines for STEM+ education jobs on STEMEd+ Jobs. "
                  "Always confirm on the employer's posting.")


def _text(text: str) -> str:
    return (text or "").replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\n", "\\n")


def _fold(line: str) -> List[str]:
    """iCalendar lines are at most 75 octets; longer ones continue with a leading space."""
    out, data = [], line.encode("utf-8")
    while len(data) > 75:
        cut = 75 if not out else 74
        while cut and (data[cut] & 0xC0) == 0x80:   # do not split a UTF-8 character
            cut -= 1
        out.append(data[:cut].decode("utf-8"))
        data = data[cut:]
    out.append(data.decode("utf-8"))
    return [out[0]] + [" " + s for s in out[1:]]


def _uid(job_id: str) -> str:
    return "".join(c if c.isalnum() or c in "-._" else "-" for c in job_id)[:120] + "@stemed-jobs"


def calendar(jobs: Iterable[Job], now: Optional[datetime] = None) -> str:
    now = now or datetime.now(timezone.utc)
    today = now.date().isoformat()
    stamp = now.strftime("%Y%m%dT%H%M%SZ")
    lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//STEMEd+//Jobs//EN", "CALSCALE:GREGORIAN",
             "X-WR-CALNAME:" + _text(CALENDAR_NAME), "X-WR-CALDESC:" + _text(CALENDAR_ABOUT)]
    entries = [e for e in (board_entry(job) for job in jobs) if e and e.get("dl")]
    for e in sorted(entries, key=lambda e: (e["dl"], e["t"])):
        try:
            day = date.fromisoformat(e["dl"][:10])
        except ValueError:
            continue
        if day.isoformat() < today:
            continue
        who = ", ".join(x for x in (e.get("org"), e.get("loc")) if x)
        lines += [
            "BEGIN:VEVENT",
            "UID:" + _uid(e["id"]),
            "DTSTAMP:" + stamp,
            "DTSTART;VALUE=DATE:" + day.strftime("%Y%m%d"),
            "DTEND;VALUE=DATE:" + (day + timedelta(days=1)).strftime("%Y%m%d"),
            "SUMMARY:" + _text("Application deadline: " + e["t"] + (f" ({who})" if who else "")),
            "DESCRIPTION:" + _text((e.get("sum") + " " if e.get("sum") else "")
                                   + "Always confirm on the employer's posting: " + e["url"]),
            "URL:" + e["url"],
            "END:VEVENT",
        ]
    lines.append("END:VCALENDAR")
    return "\r\n".join(part for line in lines for part in _fold(line)) + "\r\n"


def write_deadlines_ics(jobs: Iterable[Job], path: Path, now: Optional[datetime] = None) -> int:
    text = calendar(jobs, now)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(text.encode("utf-8"))
    return text.count("BEGIN:VEVENT")
