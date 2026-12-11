import json
import tempfile
import unittest
from pathlib import Path

from stemed_jobs.feed_sources.config import load_feeds
from stemed_jobs.importers.rss import parse_feed
from stemed_jobs.models import Feed

# A university careers feed (PageUp): items name neither the employer nor the place.
PAGEUP = b"""<?xml version="1.0"?>
<rss version="2.0"><channel><title></title>
  <item><guid>https://careers.pageuppeople.com/873/sd/en-us/job/600001</guid>
    <title>Assistant Professor of Mathematics Education</title>
    <link>https://careers.pageuppeople.com/873/sd/en-us/job/600001</link>
    <description>The Department of Mathematics and Statistics seeks a tenure-track assistant professor in mathematics education research. Review of applications begins January 15, 2027.</description>
    <pubDate>Fri, 11 Dec 2026 05:00:00 Z</pubDate>
  </item>
  <item><guid>https://jobs.example/2</guid><title>Custodian</title>
    <link>https://jobs.example/2</link><description>Clean buildings.</description>
    <author>Somewhere Else</author>
  </item>
</channel></rss>"""

SDSU = Feed("San Diego State University jobs", "https://careers.pageuppeople.com/873/sd/en-us/rss",
            employer="San Diego State University", location="San Diego, CA")


class UniversityFeedTest(unittest.TestCase):
    def test_configured_employer_and_place_fill_in(self):
        job = parse_feed(PAGEUP, SDSU)[0]
        self.assertEqual(job.company, "San Diego State University")
        self.assertEqual(job.location, "San Diego, CA")
        self.assertEqual(job.review_date, "2027-01-15")

    def test_an_item_that_names_its_employer_keeps_it(self):
        self.assertEqual(parse_feed(PAGEUP, SDSU)[1].company, "Somewhere Else")

    def test_other_feeds_are_unchanged(self):
        self.assertEqual(parse_feed(PAGEUP, Feed("Plain", "https://plain.example"))[0].company, "")

    def test_config_reads_employer_and_location(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "feeds.json"
            path.write_text(json.dumps({"feeds": [{"name": "SDSU", "url": "https://x.example/rss",
                                                   "employer": "San Diego State University", "location": "San Diego, CA"}]}))
            feed = load_feeds(path)[0]
        self.assertEqual((feed.employer, feed.location), ("San Diego State University", "San Diego, CA"))

    def test_config_refuses_an_employer_that_is_not_text(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "feeds.json"
            path.write_text(json.dumps({"feeds": [{"name": "X", "url": "https://x.example/rss", "employer": 5}]}))
            with self.assertRaises(ValueError):
                load_feeds(path)

    def test_every_university_feed_names_its_employer(self):
        feeds = load_feeds(Path(__file__).resolve().parent.parent / "config" / "feeds.json")
        own = [f for f in feeds if "pageuppeople.com" in f.url or "jobs.uiowa.edu" in f.url]
        self.assertGreaterEqual(len(own), 20)
        for feed in own:
            self.assertTrue(feed.employer, feed.name)
            self.assertTrue(feed.location, feed.name)


if __name__ == "__main__":
    unittest.main()
