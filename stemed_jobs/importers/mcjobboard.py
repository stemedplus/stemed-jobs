"""MemberClicks job boards (``<name>.mcjobboard.net``), such as SABER's.

These boards have no RSS feed. Their public listing page, ``/jobs``, is
rendered on the server and carries the listing as JSON in a
``<script id="serverApp-state">`` element; this importer reads that one page.
It does not call the board's data addresses (``/job-board-ui/api/...``), which
the board's robots.txt asks automated tools not to use, and it does not open
the individual job pages.

SABER (the Society for the Advancement of Biology Education Research) gave
STEMEd+ explicit permission to read its job board for the STEMEd+ job board,
and asked that people be sent to SABER's posting when a job is also listed
elsewhere. See "SABER job board" in the README.
"""

import html
import json
import re
from datetime import datetime, timezone
from typing import List
from urllib.parse import urlsplit

from stemed_jobs.classification import classify_job, with_teaching
from stemed_jobs.deadlines import extract_deadline, extract_review_start, parse_day
from stemed_jobs.disciplines import classify_disciplines
from stemed_jobs.models import Feed, Job

SUMMARY_LIMIT = 1500
_STATE = re.compile(r'<script id="serverApp-state"[^>]*>(.*?)</script>', re.DOTALL)
# Angular's TransferState escapes these characters in the page.
_ESCAPES = (("&q;", '"'), ("&s;", "'"), ("&l;", "<"), ("&g;", ">"), ("&a;", "&"))
_TAGS = re.compile(r"<[^>]+>")


def _text(value) -> str:
    return " ".join(html.unescape(_TAGS.sub(" ", value or "")).split())


def _day(milliseconds) -> str:
    if not isinstance(milliseconds, (int, float)) or milliseconds <= 0:
        return ""
    return datetime.fromtimestamp(milliseconds / 1000, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def listing(page: str) -> List[dict]:
    """The job records in a board's /jobs page."""
    found = _STATE.search(page)
    if not found:
        raise ValueError("The page has no serverApp-state listing (the board's layout may have changed).")
    state = found.group(1)
    for escaped, plain in _ESCAPES:
        state = state.replace(escaped, plain)
    data = json.loads(state)
    search = next((value for key, value in data.items() if key.rstrip("?").endswith("/api/job/search")), None)
    if not isinstance(search, dict) or not isinstance(search.get("items"), list):
        raise ValueError("The page's listing has no job search results (the board's layout may have changed).")
    return search["items"]


def parse_board(content: bytes, feed: Feed) -> List[Job]:
    parts = urlsplit(feed.url)
    base = "{}://{}".format(parts.scheme, parts.netloc)
    jobs = []
    for item in listing(content.decode("utf-8", errors="replace")):
        title = _text(item.get("title"))
        if not title or not item.get("id"):
            continue
        url = "{}/jobs/{}".format(base, item["id"])
        company = _text(item.get("employerName")) or feed.employer
        city, state = _text(item.get("employerAddressCity")), _text(item.get("employerAddressState"))
        location = "Remote" if item.get("remote") else ", ".join(p for p in (city, state) if p) or feed.location
        summary = _text(item.get("description"))
        how_to_apply = _text(item.get("howToApplyText"))
        published = _day(item.get("postedDate"))
        published_day = parse_day(published)
        # The board's own application deadline field; else a date stated in the text.
        stated = _day(item.get("applicationDeadline"))[:10]
        searchable = title + ". " + summary + " " + how_to_apply
        deadline = stated or (lambda d: d.isoformat() if d else "")(extract_deadline(searchable, published_day))
        review = extract_review_start(searchable, published_day)
        categories, functions = classify_job(title, summary)
        categories = with_teaching(categories, title, company)
        disciplines = list(classify_disciplines(title, summary[:SUMMARY_LIMIT], feed.disciplines))
        for discipline in feed.disciplines:  # a society board for one field: always that field
            if discipline not in disciplines:
                disciplines.append(discipline)
        jobs.append(Job(
            id=url, title=title, company=company, location=location, url=url, published=published,
            summary=summary[:SUMMARY_LIMIT], source=feed.name, source_url=feed.url,
            categories=categories, functions=functions, disciplines=disciplines,
            deadline=deadline, review_date=review.isoformat() if review else "",
            # The society chose to list it, so the keyword relevance screening is skipped.
            curated=feed.curated,
        ))
    return jobs
