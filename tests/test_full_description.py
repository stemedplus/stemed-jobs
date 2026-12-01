import unittest

from stemed_jobs import submitted
from stemed_jobs.storage.board_store import SUMMARY_CHARS, board_entry

WRAPPED = ("Right now, the [USE Center](https://urldefense.com/v3/__https://use.ku.dk/__;!!HXCxUKc!1dy0c$) "
           "is offering sabbaticals.\n\nContact [Jenny](https://urldefense.com/v3/__https://www.linkedin.com/in/jenny/*about__;Iw!!X$).")


def position(description: str) -> dict:
    return {"id": "x", "title": "Visiting Scholar in Chemistry Education", "institution": "Example University",
            "location": "Copenhagen, Denmark", "audiences": ["Faculty"], "disciplines": ["Chemistry"],
            "url": "https://example.edu/ad", "deadline": "", "review": "", "description": description,
            "approved": "2026-12-01"}


class FullDescriptionTest(unittest.TestCase):
    def test_unwraps_urldefense_and_safelinks(self):
        self.assertEqual(submitted.unwrap_links(WRAPPED).count("urldefense"), 0)
        self.assertIn("[USE Center](https://use.ku.dk/)", submitted.unwrap_links(WRAPPED))
        self.assertIn("https://www.linkedin.com/in/jenny/#about", submitted.unwrap_links(WRAPPED))
        safe = "See https://nam12.safelinks.protection.outlook.com/?url=https%3A%2F%2Fexample.edu%2Fad&data=05%7C02 now"
        self.assertEqual(submitted.unwrap_links(safe), "See https://example.edu/ad now")

    def test_summary_is_plain_text(self):
        job = submitted.to_job(position(WRAPPED))
        self.assertTrue(job.summary.startswith("Right now, the USE Center is offering sabbaticals. Contact Jenny."))
        self.assertNotIn("](", job.summary)

    def test_full_description_keeps_paragraphs_and_links(self):
        long_text = WRAPPED + "\n\n" + "More detail about the visit. " * 20
        job = submitted.to_job(position(long_text))
        self.assertIn("\n\n", job.description)
        entry = board_entry(job)
        self.assertIn("full", entry)
        self.assertIn("[USE Center](https://use.ku.dk/)", entry["full"])
        self.assertTrue(entry["sum"].endswith("…"))

    def test_short_description_has_no_full_text(self):
        job = submitted.to_job(position("A short ad."))
        self.assertLessEqual(len(job.description), SUMMARY_CHARS)
        self.assertNotIn("full", board_entry(job))


if __name__ == "__main__":
    unittest.main()
