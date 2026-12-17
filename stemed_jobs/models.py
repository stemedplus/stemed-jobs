from dataclasses import asdict, dataclass, field
from typing import List, Optional, Tuple


@dataclass(frozen=True)
class Feed:
    name: str
    url: str
    # Disciplines used for a posting when its title and hiring department name
    # none, for boards devoted to one field (e.g. MathJobs).
    disciplines: Tuple[str, ...] = ()
    # For boards that only list their newest postings: keep each posting seen in
    # an earlier run for this many days after it was posted, even when the board
    # no longer lists it. 0 (the default) keeps nothing extra.
    retain_days: int = 0
    # For a feed of editor-reviewed posts (such as the former Seekers' Hub):
    # the post's own categories decide its audience and disciplines, the
    # "Institution:", "Location:" and deadline lines in its body fill in the
    # details, and the keyword relevance screening is skipped because an editor
    # already approved it.
    curated: bool = False
    # For one employer's own job feed (a university careers site), whose items
    # don't name the employer or place: used when an item gives none.
    employer: str = ""
    location: str = ""
    # How the source is read: "rss" (the default) or "mcjobboard" (a MemberClicks
    # job board's public /jobs page, read with the board owner's permission).
    format: str = "rss"
    # When the same job is listed by several sources, a preferred source's
    # posting is the one shown (SABER asked for this), whatever the feed order.
    preferred: bool = False


@dataclass(frozen=True)
class JobBoard:
    name: str
    url: str
    disciplines: List[str]


@dataclass(frozen=True)
class Job:
    id: str
    title: str
    company: str
    location: str
    url: str
    published: Optional[str]
    summary: str
    source: str
    source_url: str
    categories: List[str]
    functions: List[str]
    disciplines: List[str]
    # Application deadline (YYYY-MM-DD) when the posting states one, else "".
    deadline: str = ""
    # Date review of applications is said to begin (YYYY-MM-DD), else "".
    review_date: str = ""
    # True for a job from a curated feed: its categories were chosen by an editor.
    curated: bool = False
    # The full description, paragraphs kept, for a position posted to STEMEd+ (the
    # page can show all of it); "" for jobs read from other boards' feeds.
    description: str = ""
    # Where the position is and how it is worked (stemed_jobs/arrangements.py): an ISO 3166-1 country code;
    # "in_person", "hybrid" or "remote"; and "yes"/"no" for whether international applicants can apply.
    # "" when the posting doesn't say.
    country: str = ""
    work_mode: str = ""
    international: str = ""

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass(frozen=True)
class FeedResult:
    """What one feed produced in a run: its jobs, or the error that stopped it."""

    feed: Feed
    jobs: List[Job] = field(default_factory=list)
    error: Optional[str] = None
