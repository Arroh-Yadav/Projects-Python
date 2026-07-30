import unittest

from analyzer import extract_skills, extract_years_experience, _semantic_similarity


class AnalyzerTests(unittest.TestCase):
    def test_extract_skills_basic(self):
        text = "Experienced Python developer with Docker and Kubernetes experience."
        skills = extract_skills(text)
        self.assertIn("Python", skills)
        # Depending on skills_db, Docker/Kubernetes may or may not be listed — assert type
        self.assertIsInstance(skills, set)

    def test_extract_years_experience_found(self):
        text = "I have 5 years of professional experience in backend development."
        years = extract_years_experience(text)
        self.assertEqual(years, 5.0)

    def test_extract_years_experience_none(self):
        text = "No explicit years mentioned here."
        years = extract_years_experience(text)
        self.assertIsNone(years)

    def test_semantic_similarity_nonzero(self):
        a = "Developed REST APIs in Python using Flask and SQLAlchemy."
        b = "Looking for a Python backend developer experienced with REST APIs and Flask."
        sim = _semantic_similarity(a, b)
        self.assertIsInstance(sim, float)
        self.assertGreater(sim, 0.0)

    def test_semantic_similarity_empty(self):
        self.assertEqual(_semantic_similarity("", ""), 0.0)


if __name__ == "__main__":
    unittest.main()
