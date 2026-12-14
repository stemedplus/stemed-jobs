"""Cross-source duplicate detection for normalized jobs.

The same posting is often syndicated to several boards under different URLs.
Two jobs are treated as duplicates when either:

* their canonical URLs match (tracking parameters, fragments, host case and
  trailing slashes are ignored), or
* they have the same normalized title *and* the same normalized, non-empty
  company. Jobs without a company never match on title alone, because generic
  titles such as "Postdoctoral Researcher" would otherwise merge unrelated ads.

The first job seen wins, so feed order in ``config/feeds.json`` acts as source
priority, except that jobs from a *preferred* source (``"preferred": true``, as
for SABER's board) come first: SABER asked that people be sent to its posting
when a job is also listed elsewhere. A preferred job also absorbs a listing
whose employer matches and whose title starts with the preferred title (or the
reverse), as when another board adds "(Tenure-track)" to the same job.
"""

import re
from typing import Iterable, List, Optional, Tuple
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from stemed_jobs.models import Job


_TRACKING_PARAMS = re.compile(r"^(?:utm_.*|gclid|fbclid|mc_cid|mc_eid)$", re.IGNORECASE)
_NON_WORD = re.compile(r"[^\w]+", re.UNICODE)


def canonical_url(url: str) -> str:
    """Return a comparison form of ``url``; the job's stored URL is left unchanged."""
    parts = urlsplit(url.strip())
    query = urlencode(
        [(key, value) for key, value in parse_qsl(parts.query, keep_blank_values=True) if not _TRACKING_PARAMS.match(key)]
    )
    path = parts.path.rstrip("/") or "/"
    return urlunsplit((parts.scheme.lower(), parts.netloc.lower(), path, query, ""))


def _normalize(text: str) -> str:
    return _NON_WORD.sub(" ", text.casefold()).strip()


def content_key(job: Job) -> Optional[Tuple[str, str]]:
    """Return (title, company) for matching across boards, or None if company is unknown."""
    title, company = _normalize(job.title), _normalize(job.company)
    if not title or not company:
        return None
    return title, company


def _same_job_longer_title(key: Tuple[str, str], preferred_keys: List[Tuple[str, str]]) -> bool:
    title, company = key
    for other_title, other_company in preferred_keys:
        if company == other_company and min(len(title), len(other_title)) >= 12 and (
            title.startswith(other_title) or other_title.startswith(title)
        ):
            return True
    return False


def dedupe_jobs(jobs: Iterable[Job], preferred_sources: Iterable[str] = ()) -> List[Job]:
    preferred = set(preferred_sources)
    jobs = list(jobs)
    if preferred:  # stable: preferred sources first, otherwise the feed order
        jobs.sort(key=lambda job: job.source not in preferred)
    seen_urls = set()
    seen_content = set()
    preferred_keys: List[Tuple[str, str]] = []
    unique = []
    for job in jobs:
        url_key = canonical_url(job.url)
        key = content_key(job)
        if url_key in seen_urls or (key is not None and key in seen_content):
            continue
        if key is not None and preferred_keys and job.source not in preferred and _same_job_longer_title(key, preferred_keys):
            continue
        if key is not None and job.source in preferred:
            preferred_keys.append(key)
        seen_urls.add(url_key)
        if key is not None:
            seen_content.add(key)
        unique.append(job)
    return unique
