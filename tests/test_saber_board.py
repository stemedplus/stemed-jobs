import json
import tempfile
import unittest
from pathlib import Path

from stemed_jobs.dedup import dedupe_jobs
from stemed_jobs.feed_sources.config import load_feeds
from stemed_jobs.importers.mcjobboard import listing, parse_board
from stemed_jobs.models import Feed, Job
from stemed_jobs.relevance import is_stem_education_relevant

FIXTURE = Path(__file__).parent / "fixtures" / "saber-jobs.html"
SABER = Feed(name="SABER Job Board", url="https://saberbio.mcjobboard.net/jobs", disciplines=("Bioscience",),
             curated=True, format="mcjobboard", preferred=True)


def _job(title, company, source, url):
    return Job(id=url, title=title, company=company, location="", url=url, published="", summary="", source=source,
               source_url="", categories=[], functions=[], disciplines=[])


class SaberBoardTests(unittest.TestCase):
    def setUp(self):
        self.jobs = parse_board(FIXTURE.read_bytes(), SABER)

    def test_reads_the_listing_in_the_page(self):
        self.assertEqual([job.title for job in self.jobs], [
            "Assistant Professor - Educator, Biological Sciences, College of Arts and Sciences",
            "Instructional Lab Manager", "Postdoctoral Research in Biology Education Research"])
        first = self.jobs[0]
        self.assertEqual(first.url, "https://saberbio.mcjobboard.net/jobs/243354")
        self.assertEqual((first.company, first.location), ("University of Cincinnati", "Cincinnati, OH"))
        self.assertEqual(first.published, "2026-12-09T14:36:02Z")
        self.assertEqual(first.deadline, "2027-01-18")
        self.assertIn("Assistant Professor – Educator", first.summary)  # entities decoded, tags removed
        self.assertNotIn("<", first.summary)
        self.assertEqual(first.source, "SABER Job Board")

    def test_every_job_is_bioscience_and_skips_keyword_screening(self):
        for job in self.jobs:
            self.assertIn("Bioscience", job.disciplines)
            self.assertTrue(job.curated)
            self.assertTrue(is_stem_education_relevant(job, "Bioscience"))
        self.assertIn("postdocs", self.jobs[2].categories)

    def test_a_page_without_the_listing_is_an_error(self):
        with self.assertRaises(ValueError):
            listing("<html><body>Maintenance</body></html>")

    def test_saber_posting_wins_over_other_boards_whatever_the_order(self):
        chronicle = _job("Assistant Professor of Biology (Tenure-track)", "Westfield State University", "Chronicle",
                         "https://jobs.chronicle.com/job/1")
        exact = _job("Genetics Lecturer", "University of Georgia", "Chronicle", "https://jobs.chronicle.com/job/2")
        other = _job("Assistant Professor of Chemistry", "Westfield State University", "Chronicle",
                     "https://jobs.chronicle.com/job/3")
        saber = [_job("Assistant Professor of Biology", "Westfield State University", "SABER Job Board",
                      "https://saberbio.mcjobboard.net/jobs/242791"),
                 _job("Genetics Lecturer", "University of Georgia", "SABER Job Board",
                      "https://saberbio.mcjobboard.net/jobs/242529")]
        kept = dedupe_jobs([chronicle, exact, other] + saber, {"SABER Job Board"})
        self.assertEqual([job.url for job in kept], [saber[0].url, saber[1].url, other.url])
        # Without a preference the first feed listed wins, as before.
        self.assertEqual(dedupe_jobs([exact, saber[1]])[0].source, "Chronicle")

    def test_short_titles_are_not_matched_by_prefix(self):
        kept = dedupe_jobs([_job("Lecturer", "U", "SABER Job Board", "https://s/1"),
                            _job("Lecturer in Physics", "U", "Chronicle", "https://c/1")], {"SABER Job Board"})
        self.assertEqual(len(kept), 2)

    def test_config_has_saber_first_with_its_permission_note(self):
        config = json.loads((Path(__file__).parents[1] / "config" / "feeds.json").read_text())
        entry = config["feeds"][0]
        self.assertEqual(entry["name"], "SABER Job Board")
        self.assertIn("explicit permission", entry["note"])
        feed = load_feeds(Path(__file__).parents[1] / "config" / "feeds.json")[0]
        self.assertEqual((feed.format, feed.preferred, feed.curated), ("mcjobboard", True, True))

    def test_config_rejects_an_unknown_format(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "feeds.json"
            path.write_text(json.dumps({"feeds": [{"name": "X", "url": "https://x", "format": "html"}]}))
            with self.assertRaises(ValueError):
                load_feeds(path)


if __name__ == "__main__":
    unittest.main()
