"""Make the jobs findable by search engines and link previews.

- index.html: the listed jobs are also written into #list as plain HTML. The page's script
  replaces that list with the searchable one as soon as it runs, so people see no change.
- jobs/<id>.html: a page of its own for each position posted to STEMEd+ (the only jobs whose
  full description we hold), with schema.org JobPosting data so Google can show it in its job
  search. Jobs read from other boards' feeds get no page: we only have a summary of them, and
  their own board is the right page for search engines to show.
"""
import html
import json
import re
from datetime import date
from pathlib import Path
from typing import Iterable, List

from stemed_jobs.arrangements import WORK_MODES, country_name
from stemed_jobs.models import Job
from stemed_jobs.storage.board_store import board_entry
from stemed_jobs.storage.rss_store import audience_label

SITE_URL = "https://stemedplus.github.io/stemed-jobs/"
SHARE_IMAGE = "https://stemedplus.github.io/stemed-start-here/home/share/stemed-jobs.png"
EMPTY_LIST = '<ol id="list"></ol>'
BAND = re.compile(r'<div class="sp-bar"><div class="sp-in">.*?</nav>(?:<a class="sp-login"[^>]*>Log [iI]n</a>)?</div></div>',
                  re.S)
FOOTER = re.compile(r'<footer class="sp-footer">.*?</footer>', re.S)
SAFE = re.compile(r"[^a-z0-9-]+")

STYLE = """
  body { margin:0; font:16px/1.6 Manrope, system-ui, sans-serif; color:#1d2433; background:#f7f8fa; }
  .wrap { max-width:820px; margin:0 auto; padding:28px 20px 48px; }
  .crumb { font-size:15px; margin:0 0 12px; } .crumb a { color:#014704; font-weight:700; }
  h1 { margin:0 0 6px; font-size:clamp(26px,4vw,36px); line-height:1.15; }
  .who { margin:0 0 18px; font-size:18px; font-weight:700; color:#3a463a; }
  .card { background:#fff; border:1px solid #d3e3d3; border-radius:16px; padding:18px 22px; margin:0 0 16px; }
  dl { display:grid; grid-template-columns:max-content 1fr; gap:4px 16px; margin:0; }
  dt { font-weight:700; color:#4a564a; } dd { margin:0; }
  .btns { display:flex; flex-wrap:wrap; gap:10px; margin:18px 0 0; }
  .btns a { display:inline-block; padding:11px 20px; border-radius:999px; font-weight:800; text-decoration:none;
            border:2px solid #014704; background:#014704; color:#fff; }
  .btns a.alt { background:#fff; color:#014704; }
"""


def page_name(job_id: str) -> str:
    return (SAFE.sub("-", job_id.lower()).strip("-") or "job") + ".html"


def iso(day: str) -> str:
    try:
        return date.fromisoformat((day or "")[:10]).isoformat()
    except ValueError:
        return ""


def describe(entry: dict) -> str:
    who = " · ".join(x for x in (entry["org"], entry["loc"]) if x)
    text = f"{who}. {entry['sum']}" if who else entry["sum"]
    return text if len(text) <= 160 else text[:157].rsplit(" ", 1)[0] + "…"


def posting_data(job: Job, entry: dict, url: str) -> dict:
    data = {
        "@context": "https://schema.org/",
        "@type": "JobPosting",
        "title": job.title,
        "description": "".join(f"<p>{html.escape(p.strip())}</p>" for p in job.description.split("\n\n") if p.strip()),
        "datePosted": iso(job.published or ""),
        "url": url,
        "directApply": False,
    }
    if entry["org"]:
        data["hiringOrganization"] = {"@type": "Organization", "name": entry["org"]}
    if job.location or job.country:
        address = {"@type": "PostalAddress", "addressLocality": job.location, "addressCountry": job.country}
        data["jobLocation"] = {"@type": "Place", "address": {k: v for k, v in address.items() if v}}
    if job.work_mode == "remote":
        data["jobLocationType"] = "TELECOMMUTE"   # Google's term for a fully remote job
        if job.country and job.international == "no":   # only when the ad says applicants must be able to work there
            data["applicantLocationRequirements"] = {"@type": "Country", "name": country_name(job.country)}
    if iso(job.deadline):
        data["validThrough"] = iso(job.deadline) + "T23:59:59"
    return {k: v for k, v in data.items() if v != ""}


def shared_parts(index_html: str):
    band = BAND.search(index_html)
    foot = FOOTER.search(index_html)
    band = band.group(0).replace('src="stemedplus-commons-logo-white.png"', 'src="../stemedplus-commons-logo-white.png"') if band else ""
    return band, foot.group(0) if foot else ""


def render_job(job: Job, entry: dict, band: str, foot: str) -> str:
    e = html.escape
    url = f"{SITE_URL}jobs/{page_name(job.id)}"
    desc = describe(entry)
    rows = [("Employer", entry["org"]), ("Location", entry["loc"]), ("Country", country_name(job.country)),
            ("Work", WORK_MODES.get(job.work_mode, "")), ("International applicants", {"yes": "Can apply", "no": "Work "
             "authorization required"}.get(job.international, "")), ("Posted", iso(entry["pub"])),
            ("Apply by", entry["dl"]), ("For", ", ".join(audience_label(a) for a in entry["aud"])), ("Fields", ", ".join(entry["disc"]))]
    details = "".join(f"<dt>{e(k)}</dt><dd>{e(v)}</dd>" for k, v in rows if v)
    body = "".join(f"<p>{e(p.strip())}</p>" for p in job.description.split("\n\n") if p.strip())
    ld = json.dumps(posting_data(job, entry, url), ensure_ascii=False).replace("</", "<\\/")
    who = " · ".join(x for x in (entry["org"], entry["loc"]) if x)
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(job.title)} · STEMEd+ Jobs</title>
<meta name="description" content="{e(desc)}">
<link rel="canonical" href="{e(url)}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="STEMEd+ Commons">
<meta property="og:title" content="{e(job.title)}">
<meta property="og:description" content="{e(desc)}">
<meta property="og:url" content="{e(url)}">
<meta property="og:image" content="{SHARE_IMAGE}">
<meta name="twitter:card" content="summary_large_image">
<link rel="stylesheet" href="../stemedplus-theme.css">
<style>{STYLE}</style>
<script type="application/ld+json">{ld}</script>
</head>
<body>
{band}
<main class="wrap">
<p class="crumb"><a href="../">← All STEMEd+ Jobs</a></p>
<h1>{e(job.title)}</h1>
<p class="who">{e(who)}</p>
<div class="card"><dl>{details}</dl></div>
<div class="card">{body}</div>
<div class="btns"><a href="{e(job.url)}" rel="noopener">Full posting and how to apply</a><a class="alt" href="../">More jobs</a></div>
</main>
{foot}
</body>
</html>
"""


def static_list(items: List[dict], paged: set) -> str:
    e = html.escape
    rows = []
    for i in items:
        href = f"jobs/{page_name(i['id'])}" if i["id"] in paged else i["url"]
        who = " · ".join(x for x in (i["org"], i["loc"]) if x)
        rows.append(f'<li><a href="{e(href)}">{e(i["t"])}</a>{" · " + e(who) if who else ""}</li>')
    return f'<ol id="list">{"".join(rows)}</ol>'


def write(out: Path, jobs: Iterable[Job]) -> int:
    """Write jobs/*.html for posted jobs and fill in index.html's list. Returns the pages written."""
    listed = [(job, entry) for job in jobs for entry in [board_entry(job)] if entry]
    listed.sort(key=lambda p: (p[1]["pub"], p[1]["t"]), reverse=True)
    index = out / "index.html"
    index_html = index.read_text(encoding="utf-8")
    band, foot = shared_parts(index_html)
    folder = out / "jobs"
    folder.mkdir(parents=True, exist_ok=True)
    for old in folder.glob("*.html"):
        old.unlink()
    paged = set()
    for job, entry in listed:
        if job.description.strip():
            (folder / page_name(job.id)).write_text(render_job(job, entry, band, foot), encoding="utf-8")
            paged.add(job.id)
    if EMPTY_LIST in index_html:
        index.write_text(index_html.replace(EMPTY_LIST, static_list([e for _, e in listed], paged), 1), encoding="utf-8")
    return len(paged)
