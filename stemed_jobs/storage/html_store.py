from html import escape
import shutil
from pathlib import Path
from typing import Dict, Iterable, List, Sequence
from urllib.parse import urlparse

from stemed_jobs.disciplines import DISCIPLINES
from stemed_jobs.models import Job, JobBoard
from stemed_jobs.relevance import is_stem_education_relevant
from stemed_jobs.storage.rss_store import AUDIENCES, audience_label, feed_relative_path


COMMONS_URL = "https://stemedplus.hcommons.org/"
# The other STEMEd+ Commons sites, linked from the bottom of the index page.
RELATED_SITES = (
    ("STEMEd+ Deadlines", "https://stemedplus.github.io/stemed-deadlines/", "every STEMEd+ deadline in one page and one calendar"),
    ("STEMEd+ Conferences", "https://stemedplus.github.io/stemed-conferences/",
     "meetings, proposal deadlines, and travel support for STEM+ education"),
    ("STEMEd+ Digest", "https://stemedplus.github.io/STEMEd-Digest/", "new journal articles, preprints, and dissertations"),
    ("STEMEd+ Funding", "https://stemedplus.github.io/stemed-funding/", "open calls and deadlines for STEM+ education"),
    ("STEM+ Education Research Graduate Programs", "https://stemedplus.github.io/stem-ed-research-programs/",
     "where to study STEM+ education research"),
    ("STEMEd+ Professional Development", "https://stemedplus.github.io/stemed-professional-development/",
     "national programs for K-12 teachers, informal educators, college faculty and instructors, and graduate students and postdocs"),
)


def _external_link(url: str, text: str) -> str:
    return '<a href="{}" target="_blank" rel="noopener noreferrer">{}<span class="vh"> (opens in a new tab)</span></a>'.format(
        escape(url, quote=True), escape(text))


LIBRARY_URL = "https://stemedplus.github.io/stemed-library/"
STEMEDPLUS_HOME_URL = "https://stemedplus.org/"
JOIN_URL = "https://stemedplus.org/join-stemed/"


def _join_box(where: str) -> str:
    """The STEMEd+ Commons invitation shown at the top and bottom of the page (same wording on every STEMEd+ site)."""
    return (
        '<div class="join join-{}" role="note"><p><strong>STEMEd+ Jobs is part of STEMEd+ Commons</strong>, which brings together teachers, researchers, and learning professionals from every field to share work, find each other, and build what comes next. '
        "Join to set up your profile, add papers, posters, slides, and other work to the {} with a DOI, "
        "and connect with teachers and researchers across fields. You can sign in through your institution, "
        "ORCID, or another provider.</p>"
        "<p>{} · {}</p></div>"
    ).format(
        where,
        '<a href="{}">STEMEd+ Library</a>'.format(LIBRARY_URL),
        _external_link(STEMEDPLUS_HOME_URL, "Visit STEMEd+ Commons"),
        _external_link(JOIN_URL, "Join STEMEd+"),
    )

LOGO_FILE = Path(__file__).with_name("stemedplus-commons-logo.png")
THEME_FILES = ("stemedplus-commons-logo-white.png", "stemedplus-theme.css", "manrope.woff")
# The green STEMEd+ Commons band shared by all STEMEd+ sites (https://github.com/stemedplus/stemedplus-theme; refreshed by the build workflow).
STEMEDPLUS_BAR = '<div class="sp-bar"><div class="sp-in"><a class="sp-logo" href="https://stemedplus.org/"><img src="stemedplus-commons-logo-white.png" alt="STEMEd+ Commons home" width="263" height="91"></a><input type="checkbox" id="sp-menu-toggle" class="sp-toggle"><label for="sp-menu-toggle" class="sp-burger"><span class="sp-burger-icon" aria-hidden="true"></span>Menu</label><nav class="sp-nav" aria-label="STEMEd+ Commons"><ul class="sp-top"><li><a href="https://stemedplus.github.io/stemed-start-here/">Why STEMEd+?</a></li><li class="sp-has sp-has-mega sp-here"><button type="button" class="sp-label" aria-haspopup="true">Find</button><svg class="sp-chev" width="12" height="12" viewBox="0 0 12 12" fill="none" aria-hidden="true"><path d="M1.5 4L6 8L10.5 4" stroke="currentColor" stroke-width="1.5"/></svg><div class="sp-sub sp-mega"><div class="sp-group"><p class="sp-head">Careers &amp; Learning</p><ul><li><a href="https://stemedplus.github.io/stemed-jobs/" aria-current="page">Jobs</a></li><li><a href="https://stemedplus.github.io/stem-ed-research-programs/">Graduate Programs</a></li><li><a href="https://stemedplus.github.io/stemed-professional-development/">Professional Development</a></li><li><a href="https://stemedplus.github.io/STEMEd-Digest/publish.html">Where to Publish</a></li></ul></div><div class="sp-group"><p class="sp-head">Research &amp; Funding</p><ul><li><a href="https://stemedplus.github.io/stemed-funding/">Funding</a></li><li><a href="https://stemedplus.github.io/stemed-funded-projects/">Funded Projects</a></li><li><a href="https://stemedplus.github.io/stemed-awards/">Awards</a></li><li><a href="https://stemedplus.github.io/STEMEd-Digest/">Digest</a></li><li><a href="https://stemedplus.github.io/stemed-conferences/">Conferences</a></li><li><a href="https://stemedplus.github.io/stemed-deadlines/">Deadlines</a></li></ul></div><div class="sp-group"><p class="sp-head">People &amp; Communities</p><ul><li><a href="https://stemedplus.github.io/stemed-collaborators/">STEMEd+ People to Meet</a></li><li><a href="https://stemedplus.github.io/stemed-lists/">STEMEd+ Lists to Join</a></li><li><a href="https://stemedplus.github.io/stemed-start-here/sites/">STEMEd+ Sites to Explore</a></li></ul></div><div class="sp-group"><p class="sp-head">Library</p><ul><li><a href="https://works.hcommons.org/collections/stemedplus/records?q=&amp;l=list&amp;p=1&amp;s=10&amp;sort=newest">STEMEd+ Library</a></li><li><a href="https://stemedplus.github.io/stemed-digital-tools/">Digital Tools</a></li></ul></div></div></li><li class="sp-has"><button type="button" class="sp-label" aria-haspopup="true">Build</button><svg class="sp-chev" width="12" height="12" viewBox="0 0 12 12" fill="none" aria-hidden="true"><path d="M1.5 4L6 8L10.5 4" stroke="currentColor" stroke-width="1.5"/></svg><div class="sp-sub sp-mega sp-mega-small sp-mega-one"><div class="sp-group"><p class="sp-head">For You &amp; Your Team</p><ul><li><a href="https://stemedplus.github.io/stemed-start-here/profile-helper/">Set Up Your STEMEd+ Profile</a></li><li><a href="https://stemedplus.github.io/stemed-start-here/build/">Create a STEMEd+ Site</a></li><li><a href="https://stemedplus.github.io/stemed-start-here/group-builder/">Create a STEMEd+ List</a></li><li><a href="https://stemedplus.org/contact-us/">Request a STEMEd+ Collection</a></li></ul></div></div></li><li class="sp-has"><button type="button" class="sp-label" aria-haspopup="true">Share</button><svg class="sp-chev" width="12" height="12" viewBox="0 0 12 12" fill="none" aria-hidden="true"><path d="M1.5 4L6 8L10.5 4" stroke="currentColor" stroke-width="1.5"/></svg><div class="sp-sub sp-mega sp-mega-small"><div class="sp-group"><p class="sp-head">Your Work</p><ul><li><a href="https://stemedplus.github.io/stemed-start-here/add-a-work/">Add a Work to the STEMEd+ Library</a></li></ul></div><div class="sp-group"><p class="sp-head">Opportunities</p><ul><li><a href="https://stemedplus.github.io/stemed-jobs/#add">Post a Job</a></li><li><a href="https://stemedplus.github.io/stemed-funding/#add">Share a Funding Opportunity</a></li><li><a href="https://stemedplus.github.io/stemed-conferences/#add">Add a Conference</a></li><li><a href="https://stemedplus.github.io/stemed-professional-development/#add">Add a Professional Development Program</a></li><li><a href="https://stemedplus.github.io/stem-ed-research-programs/#add">Add a Graduate Program</a></li><li><a href="https://stemedplus.github.io/STEMEd-Digest/publish.html#add">Suggest a Journal</a></li><li><a href="https://stemedplus.github.io/stemed-digital-tools/#add">Suggest a Digital Tool</a></li><li><a href="https://stemedplus.github.io/stemed-funded-projects/#add">Suggest a Federal Program</a></li></ul></div></div></li><li class="sp-has"><a href="https://stemedplus.org/about/">About</a><svg class="sp-chev" width="12" height="12" viewBox="0 0 12 12" fill="none" aria-hidden="true"><path d="M1.5 4L6 8L10.5 4" stroke="currentColor" stroke-width="1.5"/></svg><div class="sp-sub sp-mega sp-mega-small sp-mega-three"><div class="sp-group"><p class="sp-head">Who We Are</p><ul><li><a href="https://stemedplus.org/about/">About STEMEd+</a></li><li><a href="https://stemedplus.org/vision-research/">Vision &amp; Research</a></li><li><a href="https://stemedplus.org/governance/">Governance</a></li><li><a href="https://stemedplus.org/collaborate/">Partner with Us</a></li><li><a href="https://stemedplus.github.io/stemed-start-here/open/">Open by Design</a></li></ul></div><div class="sp-group"><p class="sp-head">Get Help</p><ul><li><a href="https://stemedplus.github.io/stemed-start-here/doors/">Not Sure Where to Start?</a></li><li><a href="https://stemedplus.org/stemed-commons-frequently-asked-questions/">FAQ</a></li><li><a href="https://support.hcommons.org/">Help &amp; Support</a></li><li><a href="https://stemedplus.org/contact-us/">Contact Us</a></li></ul></div><div class="sp-group"><p class="sp-head">Policies</p><ul><li><a href="https://about.hcommons.org/terms-of-service/" target="_blank" rel="noopener">Terms of Service<span class="sp-sr"> (opens in a new tab)</span></a></li><li><a href="https://stemedplus.org/privacy/">Privacy Statement</a></li><li><a href="https://about.hcommons.org/guidelines-for-use/" target="_blank" rel="noopener">Guidelines for Use<span class="sp-sr"> (opens in a new tab)</span></a></li></ul></div></div></li><li class="sp-btn"><a href="https://stemedplus.org/join-stemed/">Join STEMEd+</a></li></ul></nav><a class="sp-login" href="https://stemedplus.org/wp-login.php">Log in</a></div></div>'
# Notice shown under the STEMEd+ menu bar while the site is being built out.
STEMEDPLUS_NOTICE = '<div class="sp-notice" role="note" style="background:#fff7dc;border-bottom:1px solid #e8d9a0;color:#33301f;font:15px/1.5 system-ui,-apple-system,\'Segoe UI\',Roboto,sans-serif"><div style="max-width:1100px;margin:0 auto;padding:10px 20px"><strong>We are always adding resources with community help.</strong> We do not scrape the web; instead, we use public RSS feeds and APIs, or request permission where public feeds do not exist. Thank you for your contributions! <a href="https://github.com/stemedplus/stemed-jobs/issues/new?template=suggest-board.yml" style="color:#014704;font-weight:600">Suggest a resource</a> or <a href="https://stemedplus.org/contact-us/">use our contact form</a>.</div></div>'

# The STEMEd+ Commons footer, as on stemedplus.org; filled in by stemedplus-theme's apply.py.
STEMEDPLUS_FOOTER = '<footer class="sp-footer"><div class="sp-fin"><p class="sp-refresh">STEMEd+ boards update once a day, so new listings and changes can take up to 24 hours to appear.</p><p><strong>This site is part of <a href="https://stemedplus.org/">STEMEd+ Commons</a>, a Commons within <a href="https://hcommons.org/">Knowledge Commons</a>. STEMEd+ Commons brings together teachers, researchers, and learning professionals from every field to share work, find each other, and build what comes next. As an open access platform, STEMEd+ Commons helps ensure STEM+ teaching and STEM+ education research are accessible for all people, in all communities. This material is based upon work supported by the National Science Foundation under grants </strong><a href="https://www.nsf.gov/awardsearch/show-award/?AWD_ID=2226271">OAC-2226271</a><strong>, </strong><a href="https://www.nsf.gov/awardsearch/show-award/?AWD_ID=2321946">DRL-2321946</a><strong>, </strong><a href="https://www.nsf.gov/awardsearch/show-award/?AWD_ID=2531819">OAC-2531819</a> and by Michigan State University through the <a href="https://research.msu.edu/find-funding/msu-funding-opportunities/jenison-support">Jenison Fund</a>.</p></div><script data-goatcounter="https://stemedplus.goatcounter.com/count" async src="https://gc.zgo.at/count.js"></script></footer>'


BOARD_TEMPLATE = Path(__file__).with_name("board.html")


def render_index_html() -> str:
    """The STEMEd+ Jobs page. The listings themselves load from board.json (see board_store.py)."""
    related = "".join(
        "<li>{}: {}</li>".format(_external_link(url, name), escape(about)) for name, url, about in RELATED_SITES
    )
    html = BOARD_TEMPLATE.read_text(encoding="utf-8")
    for key, value in (
        ("%%BAR%%", STEMEDPLUS_BAR),
        ("%%NOTICE%%", STEMEDPLUS_NOTICE),
        ("%%JOIN_TOP%%", _join_box("top")),
        ("%%JOIN_BOTTOM%%", _join_box("bottom")),
        ("%%RELATED%%", related),
        ("%%FOOTER%%", STEMEDPLUS_FOOTER),
    ):
        html = html.replace(key, value)
    return html


def write_index_html(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(render_index_html(), encoding="utf-8")
    shutil.copyfile(LOGO_FILE, path.parent / LOGO_FILE.name)
    for name in THEME_FILES:
        shutil.copyfile(LOGO_FILE.with_name(name), path.parent / name)


def _anchor_id(discipline: str) -> str:
    return "discipline-" + "-".join(discipline.lower().replace("&", " and ").split())


def _job_link(job: Job) -> str:
    url = escape(job.url, quote=True)
    if urlparse(job.url).scheme.lower() not in ("http", "https"):
        return escape(job.title)
    return '<a href="{}" rel="noopener noreferrer">{}</a>'.format(url, escape(job.title))


def render_audience_html(
    jobs: Iterable[Job],
    audience: str,
    boards: Sequence[JobBoard],
    feed_base_url: str = "/feeds",
) -> str:
    if audience not in AUDIENCES:
        raise ValueError("Unsupported audience: {}".format(audience))

    grouped: Dict[str, List[Job]] = {discipline: [] for discipline in DISCIPLINES}
    for job in jobs:
        if audience not in job.categories:
            continue
        for discipline in DISCIPLINES:
            if (
                discipline in job.disciplines
                and is_stem_education_relevant(job, discipline)
            ):
                grouped[discipline].append(job)

    feed_base_url = feed_base_url.rstrip("/")
    lines = [
        '<nav aria-label="{} jobs by discipline">'.format(escape(audience_label(audience))),
        '<div class="wp-block-buttons is-content-justification-center">',
    ]
    for discipline in DISCIPLINES:
        anchor = _anchor_id(discipline)
        lines.append(
            '<div class="wp-block-button"><a class="wp-block-button__link wp-element-button" '
            'href="#{}">{}</a></div>'.format(anchor, escape(discipline))
        )
    lines.extend(["</div>", "</nav>"])

    for discipline in DISCIPLINES:
        lines.append("<section>")
        lines.append('<h2 id="{}">{}</h2>'.format(_anchor_id(discipline), escape(discipline)))
        feed_url = "{}/{}".format(
            escape(feed_base_url, quote=True),
            escape(feed_relative_path(audience, discipline), quote=True),
        )
        lines.append(
            '<p><a href="{}" type="application/rss+xml">RSS feed: {} {}</a></p>'.format(
                feed_url, escape(discipline), escape(audience_label(audience))
            )
        )

        relevant_boards = [board for board in boards if discipline in board.disciplines]
        if relevant_boards:
            lines.append("<p>Related job boards:</p>")
            lines.append("<ul>")
            for board in relevant_boards:
                lines.append(
                    '<li><a href="{}" rel="noopener noreferrer">{}</a></li>'.format(
                        escape(board.url, quote=True), escape(board.name)
                    )
                )
            lines.append("</ul>")

        if not grouped[discipline]:
            lines.append("<p>No matching {} jobs in the current feed.</p>".format(escape(audience_label(audience).lower())))
        else:
            lines.append("<ul>")
            for job in grouped[discipline]:
                details = [escape(job.source)]
                if job.location:
                    details.append(escape(job.location))
                if job.published:
                    details.append(escape(job.published[:10]))
                lines.append(
                    "<li>{} <span>({})</span></li>".format(_job_link(job), " · ".join(details))
                )
            lines.append("</ul>")
        lines.append("</section>")

    return "\n".join(lines) + "\n"


def write_audience_html(
    jobs: Iterable[Job],
    audience: str,
    boards: Sequence[JobBoard],
    path: Path,
    feed_base_url: str = "/feeds",
) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        render_audience_html(jobs, audience, boards, feed_base_url),
        encoding="utf-8",
    )
