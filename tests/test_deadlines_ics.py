import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

from stemed_jobs import submitted
from stemed_jobs.storage.ics_store import calendar, write_deadlines_ics

NOW = datetime(2026, 12, 8, 12, tzinfo=timezone.utc)


def job(title: str, deadline: str):
    return submitted.to_job({
        "id": title.lower().replace(" ", "-"), "title": title, "institution": "Example University",
        "location": "Lansing, MI", "audiences": ["Faculty"], "disciplines": ["Chemistry"],
        "url": "https://example.edu/ad", "deadline": deadline, "review": "",
        "description": "Teach and study chemistry education.", "approved": "2026-12-01"})


class DeadlinesCalendarTest(unittest.TestCase):
    def test_upcoming_deadlines_only(self):
        text = calendar([job("Assistant Professor of Chemistry Education", "2027-01-15"),
                         job("Lecturer in Chemistry Education", "2026-11-30"),
                         job("Postdoc in Chemistry Education", "")], NOW)
        self.assertEqual(text.count("BEGIN:VEVENT"), 1)
        self.assertIn("DTSTART;VALUE=DATE:20270115", text)
        self.assertIn("DTEND;VALUE=DATE:20270116", text)
        unfolded = text.replace("\r\n ", "")
        self.assertIn("SUMMARY:Application deadline: Assistant Professor of Chemistry Education (Example Universit"
                      "y\\, Lansing\\, MI)", unfolded)
        self.assertIn("URL:https://example.edu/ad", unfolded)
        self.assertTrue(all(len(line.encode("utf-8")) <= 75 for line in text.split("\r\n")))

    def test_written_where_the_deadlines_board_reads_it(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "feeds" / "deadlines.ics"
            self.assertEqual(write_deadlines_ics([job("Professor of Chemistry Education", "2027-02-01")], path, NOW), 1)
            self.assertTrue(path.read_text(encoding="utf-8").startswith("BEGIN:VCALENDAR"))


if __name__ == "__main__":
    unittest.main()
