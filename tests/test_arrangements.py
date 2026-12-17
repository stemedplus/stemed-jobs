"""Country, in person/hybrid/remote, and international applicants (stemed_jobs/arrangements.py)."""
import datetime as dt
import unittest

from stemed_jobs import arrangements as A
from stemed_jobs import submitted
from stemed_jobs.models import Job
from stemed_jobs.storage.board_store import board_entry, build_board
from stemed_jobs.storage.job_pages import posting_data


def job(**kw):
    base = dict(id="x", title="Assistant Professor of Science Education", company="Made-Up University", location="",
                url="https://example.org/job", published="2026-12-01T00:00:00Z", summary="", source="Test feed",
                source_url="", categories=["faculty"], functions=[], disciplines=["Science Education"])
    base.update(kw)
    return Job(**base)


class Country(unittest.TestCase):
    def test_standard_list(self):
        names = dict(A.countries())
        self.assertEqual(len(names), 249)   # ISO 3166-1
        self.assertEqual((names["US"], names["KR"], names["BO"]), ("United States", "South Korea", "Bolivia"))
        self.assertEqual(A.country_code("Korea, Republic of"), "KR")
        self.assertEqual(A.country_code("U.K."), "GB")

    def test_locations_seen_on_the_board(self):
        cases = {
            "East Lansing, Michigan": "US", "Los Angeles, CA": "US", "Main Campus (Gainesville, FL)": "US",
            "London, KY": "US", "Lake Charles, LA, Louisiana Community and Technical Colleges System": "US",
            "Jacksonville, AL (Main Campus)": "US", "Main Campus - Academic Toledo, OH": "US", "Bristol, RI": "US",
            "Las Cruces, New Mexico": "US", "Newark, New Jersey": "US", "Atlanta, Georgia": "US", "Arkansas": "US",
            "United Kingdom (UK)": "GB", "Edinburgh, Scotland": "GB", "Copenhagen, Denmark": "DK",
            "Toronto, Ontario": "CA", "Vancouver, BC": "CA", "Victoria, British Columbia": "CA",
            "Melbourne, Victoria, Australia": "AU", "Seoul, South Korea": "KR", "Mexico City, Mexico": "MX",
            # Not enough to say: a bare city or campus, or no place at all
            "Nashville": "", "Athens": "", "VCU Main Campus": "", "Remote": "", "": "", "Okmulgee, Campus Locations": "",
        }
        for location, code in cases.items():
            with self.subTest(location=location):
                self.assertEqual(A.country_from_location(location), code)

    def test_a_feed_that_lists_one_country(self):
        self.assertEqual(A.country_of_feed("https://careers.aapt.org/jobsrss/?countrycode=US"), "US")
        self.assertEqual(A.country_of_feed("https://careers.pageuppeople.com/782/cw/en-us/rss", "East Lansing, MI"), "US")
        self.assertEqual(A.country_of_feed("https://jobrxiv.org/?feed=job_feed"), "")   # jobs from anywhere


class WorkMode(unittest.TestCase):
    def test_only_what_the_ad_says(self):
        cases = {
            ("Remote", ""): "remote",
            ("Hybrid - East Lansing, MI", ""): "hybrid",
            ("", "This is a fully remote position open to candidates in any state."): "remote",
            ("", "This is a hybrid position with two days a week on campus."): "hybrid",
            ("", "The role is on-site at our Boston office."): "in_person",
            ("", "This is an on-site position."): "in_person",
            ("", "This position is not eligible for remote work."): "in_person",
            ("", "On-site work with occasional remote work possible."): "hybrid",
            ("", "Teach hybrid courses and online sections in biology."): "",  # course formats don't count
            ("", "Assistant Professor of Physics Education."): "",
        }
        for (location, text), mode in cases.items():
            with self.subTest(text=text or location):
                self.assertEqual(A.work_mode(location, text), mode)


class International(unittest.TestCase):
    def test_only_what_the_ad_says(self):
        cases = {
            "Visa sponsorship is available for the successful candidate.": "yes",
            "International applicants are encouraged to apply.": "yes",
            "The university is unable to sponsor visas for this position.": "no",
            "Applicants must be authorized to work in the United States.": "no",
            "Candidates must be able to work without visa sponsorship.": "no",
            "U.S. citizenship is required.": "no",
            # An offer of sponsorship wins over a general line
            "Applicants must be authorized to work in the US; H-1B sponsorship is available for this role.": "yes",
            "We seek a postdoc in chemistry education research.": "",
        }
        for text, answer in cases.items():
            with self.subTest(text=text):
                self.assertEqual(A.international(text), answer)


class Annotate(unittest.TestCase):
    def test_form_answers_win_and_feed_country_fills_in(self):
        posted = job(location="Anywhere", country="CA", work_mode="remote", international="yes",
                     summary="Applicants must be authorized to work in the United States.")
        read = job(location="Nashville", summary="This is a hybrid position. Visa sponsorship is not available.")
        posted, read = A.annotate([posted, read], {"Test feed": "US"})
        self.assertEqual((posted.country, posted.work_mode, posted.international), ("CA", "remote", "yes"))
        self.assertEqual((read.country, read.work_mode, read.international), ("US", "hybrid", "no"))


class Form(unittest.TestCase):
    def test_the_job_form_asks_and_keeps_the_answers(self):
        text = """### Position title
Postdoc in DBER
### Institution or organization
Made-Up University
### Location
Aarhus
### Country
Denmark
### In person, hybrid, or remote?
Hybrid
### Open to international applicants?
Yes
### Who is this position for?
Postdoc
### Link to the official posting
https://example.org/postdoc
### Description
A made-up postdoc."""
        position, problems = submitted.from_email(text, dt.date(2026, 12, 17))
        self.assertEqual(problems, [])
        self.assertEqual((position["country"], position["work_mode"], position["international"]), ("DK", "hybrid", "yes"))
        j = submitted.to_job(position)
        self.assertEqual((j.country, j.work_mode, j.international), ("DK", "hybrid", "yes"))
        unsure, _ = submitted.from_email(text.replace("Denmark", submitted.MANY_COUNTRIES).replace("\nYes", "\nNot sure"),
                                         dt.date(2026, 12, 17))
        self.assertEqual((unsure["country"], unsure["international"]), ("", ""))
        self.assertIn("isn't one we know", " ".join(submitted.from_email(text.replace("Denmark", "Atlantis"),
                                                                          dt.date(2026, 12, 17))[1]))

    def test_the_form_lists_every_country(self):
        template = submitted.public_template()
        self.assertIn('label: "Country"', template)
        self.assertEqual(sum(f'        - "{name}"' in template for _, name in A.countries()), 249)


class Board(unittest.TestCase):
    def test_board_and_job_page_carry_the_three(self):
        j = job(location="Aarhus", country="DK", work_mode="remote", international="no",
                summary="A position in science education research.", description="A made-up position.")
        entry = board_entry(j)
        self.assertEqual((entry["cty"], entry["wm"], entry["intl"]), ("DK", "remote", "no"))
        board = build_board([j], [], dt.datetime(2026, 12, 17, tzinfo=dt.timezone.utc))
        self.assertEqual(board["countries"], {"DK": "Denmark"})
        data = posting_data(j, entry, "https://example.org/page")
        self.assertEqual(data["jobLocation"]["address"]["addressCountry"], "DK")
        self.assertEqual(data["jobLocationType"], "TELECOMMUTE")
        self.assertEqual(data["applicantLocationRequirements"]["name"], "Denmark")


if __name__ == "__main__":
    unittest.main()
