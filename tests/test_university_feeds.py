import json
from urllib.parse import urlparse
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

# The shape of a real PageUp item: a short <description>, the full posting in job:description.
PAGEUP_FULL = b"""<?xml version="1.0"?>
<rss version="2.0" xmlns:a10="http://www.w3.org/2005/Atom"><channel xmlns:job="http://pageuppeople.com/"><title />
  <item><guid isPermaLink="true">https://careers.pageuppeople.com/782/cw/en-us/job/526300</guid>
    <link>https://careers.pageuppeople.com/782/cw/en-us/job/526300</link>
    <title>Assistant Professor</title><description>Science education</description>
    <pubDate>Thu, 10 Dec 2026 21:00:00 Z</pubDate>
    <job:description>&lt;p&gt;The Department of Teacher Education seeks an assistant professor of science education to prepare future K-12 science teachers and lead research on science teaching.&lt;/p&gt;</job:description>
    <job:closingDate>Mon, 15 Feb 2027 04:55:00 GMT</job:closingDate>
    <job:location>Michigan|East Lansing</job:location>
    <job:businessLayer1>College Of Education</job:businessLayer1>
  </item>
  <item><guid isPermaLink="true">https://careers.pageuppeople.com/782/cw/en-us/job/526301</guid>
    <link>https://careers.pageuppeople.com/782/cw/en-us/job/526301</link>
    <title>Continuing Academic Specialist</title><description>Curriculum</description>
    <pubDate>Thu, 10 Dec 2026 21:00:00 Z</pubDate>
    <job:description>&lt;p&gt;Open until filled.&lt;/p&gt;</job:description>
    <job:closingDate>Fri, 04 Aug 2028 03:55:00 GMT</job:closingDate>
    <job:location>Michigan|In State|Detroit</job:location>
  </item>
</channel></rss>"""

MSU = Feed("Michigan State University jobs", "https://careers.pageuppeople.com/782/cw/en-us/rss",
           employer="Michigan State University", location="East Lansing, MI")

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

    def test_pageup_full_description_place_and_closing_date(self):
        first, second = parse_feed(PAGEUP_FULL, MSU)
        self.assertIn("prepare future K-12 science teachers", first.summary)
        self.assertTrue(first.summary.startswith("Science education. "))
        self.assertEqual(first.location, "East Lansing, Michigan")
        self.assertEqual(first.deadline, "2027-02-15")
        self.assertEqual(first.company, "Michigan State University")
        self.assertEqual(second.location, "Detroit, Michigan")
        self.assertEqual(second.deadline, "")          # a closing date years away means open until filled

    def test_the_field_comes_from_the_title_and_opening_not_university_boilerplate(self):
        music = PAGEUP_FULL.replace(b"<title>Assistant Professor</title><description>Science education</description>",
                                    b"<title>Teaching Assistant Professor, Music</title><description>Collaborative piano</description>", 1)
        music = music.replace(b"The Department of Teacher Education seeks an assistant professor of science education to prepare future K-12 science teachers and lead research on science teaching.",
                              b"The Music Department seeks a collaborative pianist." + b" Lorem ipsum." * 80
                              + b" The university includes the School of Medicine and Health Sciences, and offers medical, nursing and public health programs.", 1)
        job = parse_feed(music, MSU)[0]
        self.assertNotIn("Health Education", job.disciplines)
        self.assertIn("public health programs", job.summary)          # the whole posting is still kept
        science = parse_feed(PAGEUP_FULL, MSU)[0]
        self.assertTrue(science.disciplines)                          # a field named in the opening still counts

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
        def host(url):  # exact host names, not "contains" (CodeQL: incomplete URL substring sanitization)
            return (urlparse(url).hostname or "").lower()
        own = [f for f in feeds if host(f.url).endswith(".pageuppeople.com") or host(f.url) == "jobs.uiowa.edu"]
        self.assertGreaterEqual(len(own), 90)
        for feed in own:
            self.assertTrue(feed.employer, feed.name)
            self.assertTrue(feed.location, feed.name)


if __name__ == "__main__":
    unittest.main()
