import json
import re
import tempfile
import unittest
from pathlib import Path

from stemed_jobs import submitted
from stemed_jobs.storage import job_pages
from stemed_jobs.storage.html_store import write_index_html


class JobPagesTests(unittest.TestCase):
    def test_posted_jobs_get_a_page_and_every_job_is_in_the_plain_list(self):
        jobs = submitted.load().jobs
        self.assertTrue(jobs)
        with tempfile.TemporaryDirectory() as d:
            out = Path(d)
            write_index_html(out / "index.html")
            written = job_pages.write(out, jobs)
            self.assertEqual(written, len([j for j in jobs if j.description.strip()]))
            index = (out / "index.html").read_text()
            pages = sorted((out / "jobs").glob("*.html"))
            for page in pages:
                self.assertIn(f'href="jobs/{page.name}"', index)
                text = page.read_text()
                data = json.loads(re.search(r'ld\+json">(.*?)</script>', text, re.S).group(1))
                self.assertEqual(data["@type"], "JobPosting")
                for key in ("title", "description", "datePosted", "hiringOrganization", "jobLocation"):
                    self.assertIn(key, data)
                self.assertNotIn("<script", data["description"])

    def test_page_names_are_safe(self):
        self.assertEqual(job_pages.page_name("submitted:Some Job/2026"), "submitted-some-job-2026.html")
