import unittest

from stemed_jobs.models import Job
from stemed_jobs.relevance import is_stem_education_relevant


def _faculty(title):
    return Job(id=title, title=title, company="", location="", url="https://jobs.example/" + title, published="",
               summary="", source="", source_url="", categories=["faculty", "teaching"], functions=[], disciplines=["Health Education"])


class ClinicalPracticeTest(unittest.TestCase):
    def test_practicing_clinicians_with_an_instructor_rank_are_not_teaching_jobs(self):
        for title in ["Clinical Instructor (Fellow) | OBGYN | SOM | M89930",
                      "OBGYN Provider (NP), Department of OBGYN - Instructor",
                      "Clinical Instructor for Emergency Medicine",
                      "Instructor/Resident-Fixed Term",
                      "Instructor - Geriatrics (Nurse Practitioner)"]:
            self.assertFalse(is_stem_education_relevant(_faculty(title), "Health Education"), title)

    def test_nursing_and_health_professions_teaching_stays(self):
        for title in ["Clinical Nursing Instructor (Part-time/Temporary)",
                      "Nursing Instructor - Pediatrics and Medical Surgical Nursing",
                      "NP Clinical Instructor or Assistant Professor",
                      "Adjunct Instructor - Emergency Medical Services (EMS) Education",
                      "Adjunct Instructor - Dental Hygiene",
                      "Teaching Faculty, Medical Education and Scholarship"]:
            self.assertTrue(is_stem_education_relevant(_faculty(title), "Health Education"), title)


if __name__ == "__main__":
    unittest.main()
