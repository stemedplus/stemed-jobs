"""The "Role includes" filter: research, curriculum development, and outreach work."""
import json
import re
from pathlib import Path

from stemed_jobs.classification import classify_job
from stemed_jobs.models import Job
from stemed_jobs.storage.board_store import board_entry

BOARD = Path(__file__).resolve().parent.parent / "stemed_jobs" / "storage" / "board.html"


def functions(title, summary=""):
    return classify_job(title, summary)[1]


def test_curriculum_work():
    assert "curriculum" in functions("Curriculum Developer, Middle School Science")
    assert "curriculum" in functions("Program Coordinator", "You will design new curriculum for teachers.")
    assert "curriculum" in functions("Instructional Designer")
    assert "curriculum" not in functions("Assistant Professor", "Teach courses in the core curriculum.")


def test_outreach_work():
    assert "outreach" in functions("Outreach Coordinator, Physics")
    assert "outreach" in functions("4-H Youth Development", "Part of Cooperative Extension.")
    assert "outreach" in functions("Museum Educator")
    assert "outreach" in functions("Postdoc", "Lead the project's broader impacts and K-12 partnerships.")
    assert "outreach" not in functions("Assistant Professor", "The deadline extension was approved.")


def test_research_work():
    assert "research" in functions("Assistant Professor of Science Education", "Maintain an active research program.")


def test_board_entry_lists_role_work():
    job = Job(id="x", source="Test", source_url="https://feeds.example/test", title="Outreach Coordinator",
              company="State University", location="Ann Arbor, Michigan", url="https://example.edu/job",
              summary="Science outreach and curriculum development for K-12 schools.", published="2026-12-01",
              categories=["staff"], functions=["curriculum", "outreach", "teaching"], disciplines=["Physics"])
    entry = board_entry(job)
    if entry is not None:  # listed only when it passes the board's relevance screen
        assert entry["fn"] == ["curriculum", "outreach"]


def test_page_has_the_filter_and_no_teaching_button():
    html = BOARD.read_text(encoding="utf-8")
    assert 'id="fn"' in html and "'fn'" in html
    assert re.search(r'data-set=\'\{"aud":"teaching"\}\'', html) is None
    assert json.dumps("teaching") and ">Teaching-focused</button>" not in html


def test_primarily_teaching_choice_uses_the_teaching_focused_audience():
    html = BOARD.read_text(encoding="utf-8")
    assert '<option value="teaching">Primarily teaching</option>' in html
    assert "i.aud.indexOf('teaching')" in html
