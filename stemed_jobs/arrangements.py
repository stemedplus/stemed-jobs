"""Where a position is, how it is worked, and whether international applicants can apply.

Three facts for the board's filters and each job's card:

- country: an ISO 3166-1 code (countries.json), from the job's location; failing that, the feed's own country
  (a feed that only lists one country's jobs: a board's ``countrycode=US`` feed, or a single university's feed).
- work mode: "in_person", "hybrid", or "remote", only when the ad says so.
- international: "yes" when the ad says international applicants can apply (visa sponsorship, international
  applicants welcome), "no" when it rules them out (must already be authorized to work there, no sponsorship).

A position posted to STEMEd+ states all three on the form; for jobs read from feeds they are read from the ad's own
words, like its deadline. Nothing is guessed: what an ad does not say stays "" (shown as "Not stated").
"""
from __future__ import annotations

import json
import re
from dataclasses import replace
from functools import lru_cache
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Tuple
from urllib.parse import parse_qs, urlparse

DATA = Path(__file__).with_name("countries.json")
WORK_MODES = {"in_person": "In person", "hybrid": "Hybrid", "remote": "Remote"}
INTERNATIONAL = {"yes": "Open to international applicants", "no": "Work authorization required"}


@lru_cache(maxsize=1)
def _data() -> dict:
    return json.loads(DATA.read_text(encoding="utf-8"))


def countries() -> List[Tuple[str, str]]:
    """Every country as (ISO 3166-1 code, name), by name."""
    return [(c["code"], c["name"]) for c in _data()["countries"]]


def country_name(code: str) -> str:
    return dict(countries()).get(code or "", "")


def country_code(name: str) -> str:
    """The ISO code for a country named as countries.json names it (or one of its other names); "" if none."""
    key = _key(name)
    return _names().get(key, "") if key else ""


def _key(text: str) -> str:
    return " ".join(re.sub(r"[^\w]+", " ", (text or "").lower().replace(".", "")).split())


@lru_cache(maxsize=1)
def _names() -> Dict[str, str]:
    out = {}
    for c in _data()["countries"]:
        for name in [c["name"], *c.get("also", [])]:
            out[_key(name)] = c["code"]
    return out


@lru_cache(maxsize=1)
def _country_pattern() -> re.Pattern:
    # Longest names first, so "United States of America" wins over "United States", and "Guinea-Bissau" over "Guinea".
    names = sorted({n for c in _data()["countries"] for n in [c["name"], *c.get("also", [])]}, key=len, reverse=True)
    # "US" and "UK" only as whole words in capitals, so "us" in a sentence is not a country.
    alts = [re.escape(n) if n not in ("US", "UK") else n for n in names]
    return re.compile(r"(?<![\w.])(" + "|".join(alts) + r")(?![\w])", re.I)


@lru_cache(maxsize=1)
def _regions() -> Tuple[Dict[str, str], Dict[str, str]]:
    """State and province names, and their two-letter codes, -> country code."""
    names, codes = {}, {}
    for country, regions in _data()["regions"].items():
        for r in regions:
            names[r["name"].lower()] = country
            codes.setdefault(r["code"], country)   # a US code wins a clash (none today)
    return names, codes


def country_from_location(location: str) -> str:
    """The country a location names: a state or province (US, Canada, Australia), or a country. "" if none.

    A state or province decides first, so "London, KY" is the United States and "New Mexico" is not Mexico;
    "Georgia" alone is read as the US state."""
    text = " ".join((location or "").split())
    if not text or re.fullmatch(r"(?i)(fully |100% )?remote|online|various|multiple locations|tbd|n/?a", text):
        return ""
    names, codes = _regions()
    lowered = text.lower()
    for name in sorted(names, key=len, reverse=True):
        if re.search(r"(?<![\w])" + re.escape(name) + r"(?![\w])", lowered):
            # A country named too ("Perth, Western Australia, Australia") agrees; "Victoria, British Columbia" is Canada.
            return names[name]
    for code in re.findall(r"(?:,|\(|\s-)\s*([A-Z]{2})\b(?!\.)", text):
        if code in codes and not _country_pattern().search(text):
            return codes[code]
    m = _country_pattern().search(text)
    if m:
        name = m.group(1)
        if name in ("us", "uk"):   # lower-case words, not the abbreviations
            return ""
        return _names().get(_key(name), "")
    return ""


def country_of_feed(url: str, location: str = "") -> str:
    """The country a feed lists jobs in, when it lists only one: ``countrycode=US`` in its address, or the place
    the feed's configuration gives (a single university's feed). "" for feeds from anywhere."""
    query = parse_qs(urlparse(url or "").query)
    for key in ("countrycode", "country"):
        value = (query.get(key) or [""])[0].upper()
        if len(value) == 2 and country_name(value):
            return value
    return country_from_location(location)


# ------------------------------------------------------------------ work mode
_NOT_REMOTE = re.compile(r"\b(not (?:eligible|available|open) for remote|no remote|remote work is not|cannot be (?:performed|done) remotely|"
                         r"(?:is|are) not remote)\b", re.I)
_HYBRID = re.compile(r"\bhybrid (?:work|position|role|job|schedule|arrangement|work arrangement|work schedule|option|remote|"
                     r"telework|work model)\b|\b(?:position|role|job) is hybrid\b|\bhybrid\s*\((?:remote|on-?site|in-person)|"
                     r"\b(?:partially|partly) remote\b|\bremote (?:and|/) (?:on-?site|in-person)\b", re.I)
_REMOTE = re.compile(r"\b(?:fully|100%|completely|entirely) remote\b|\bremote[- ](?:position|role|job|work|opportunity|eligible|"
                     r"friendly)\b|\bwork (?:fully |entirely )?remotely\b|\bposition is remote\b|\btelework(?:ing)? position\b|"
                     r"\bwork from (?:home|anywhere)\b", re.I)
_IN_PERSON = re.compile(r"\bon-?site (?:position|role|job|work|presence)\b|\b(?:position|role|job) is on-?site\b|"
                        r"\bin-person (?:position|role|job|work)\b|\b(?:position|role|job) is in[- ]person\b|\bfully on-?site\b|"
                        r"\b100% on-?site\b|\bwork (?:is )?(?:performed )?on-?site\b|\(on-?site\)", re.I)


def work_mode(location: str, text: str) -> str:
    """"in_person", "hybrid", or "remote" when the ad says so, else "". Course formats ("hybrid courses",
    "teach online") don't count: only the work itself."""
    loc = (location or "").lower()
    if re.search(r"\bhybrid\b", loc):
        return "hybrid"
    if re.search(r"\bremote\b", loc):
        return "hybrid" if re.search(r"on-?site|in[- ]person", loc) else "remote"
    words = text or ""
    says_not_remote = bool(_NOT_REMOTE.search(words))
    cleaned = _NOT_REMOTE.sub(" ", words)
    if _HYBRID.search(cleaned):
        return "hybrid"
    remote, onsite = bool(_REMOTE.search(cleaned)), bool(_IN_PERSON.search(cleaned)) or says_not_remote
    if remote and onsite:
        return "hybrid"
    return "remote" if remote else "in_person" if onsite else ""


# ------------------------------------------------------------------ international applicants
_OPEN = re.compile(
    r"\bvisa sponsorship (?:is |may be |will be )?(?:available|provided|offered|possible)\b|"
    r"\b(?:will|can|able to|is able to|are able to) sponsor\b|\bsponsorship (?:is |will be |may be )?(?:available|provided|offered)\b|"
    r"\b(?:international|foreign|overseas) (?:applicants|candidates|scholars|students) (?:are |is )?(?:welcome|encouraged|eligible|"
    r"(?:strongly |also )?encouraged to apply|welcome to apply|may apply|can apply)\b|"
    r"\bopen to (?:international (?:applicants|candidates)|applicants of all nationalities|all nationalities|candidates worldwide|"
    r"applicants worldwide)\b|\bregardless of (?:nationality|citizenship)\b|\bh-?1b (?:visa )?sponsorship (?:is )?available\b|"
    r"\bno (?:citizenship|nationality) (?:restrictions?|requirements?)\b", re.I)
_CLOSED = re.compile(
    r"\b(?:unable|not able) to (?:provide |offer )?(?:visa )?sponsor|\b(?:will|does|do|can|cannot|can't|won't) not (?:provide |offer )?"
    r"(?:visa |employment |immigration )?sponsor|\bcannot (?:provide |offer )?(?:visa )?sponsor|\bno (?:visa |immigration |employment )?"
    r"sponsorship\b|\bwithout (?:the need for )?(?:current or future )?(?:visa |employment |immigration )?sponsorship\b|"
    r"\bsponsorship (?:is |will )?not (?:be )?(?:available|provided|offered)\b|"
    r"\bmust (?:be|already be|currently be) (?:legally )?(?:authorized|eligible|permitted) to work in\b|"
    r"\b(?:u\.?s\.?|united states|american) citizenship (?:is )?required\b|\bmust be a (?:u\.?s\.?|united states) citizen\b|"
    r"\b(?:u\.?s\.?|united states) citizens? (?:and|or) (?:lawful )?permanent residents? only\b|"
    r"\bonly (?:u\.?s\.?|united states) citizens\b|\bmust (?:have|hold) (?:the )?(?:existing )?right to work in\b", re.I)


def international(text: str) -> str:
    """"yes" when the ad says international applicants can apply, "no" when it rules out those who need a visa or
    work permit, else "". An offer of sponsorship wins over a general line elsewhere in the ad."""
    if _OPEN.search(text or ""):
        return "yes"
    return "no" if _CLOSED.search(text or "") else ""


# ------------------------------------------------------------------ the three, for a job
def annotate(jobs: Iterable, feed_country: Optional[Dict[str, str]] = None) -> List:
    """The jobs with their country, work mode, and international answer filled in where they have none (a position
    posted to STEMEd+ comes with its poster's answers). ``feed_country`` maps a feed's name to the country it lists."""
    feed_country = feed_country or {}
    out = []
    for job in jobs:
        text = " ".join(x for x in (job.title, job.summary, job.description) if x)
        out.append(replace(job,
                           country=job.country or country_from_location(job.location) or feed_country.get(job.source, ""),
                           work_mode=job.work_mode or work_mode(job.location, text),
                           international=job.international or international(text)))
    return out
