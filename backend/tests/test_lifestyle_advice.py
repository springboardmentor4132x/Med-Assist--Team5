"""Tests for Lifestyle Advice (Member 3). Uses Python's built-in unittest.
Run:  python -m unittest discover -s tests -v      (pytest also works: pytest)
"""
import json
import re
import unittest

from backend.app.modules.recommendation.lifestyle_advice import generate_lifestyle_advice
from backend.app.modules.recommendation.lifestyle_advice.knowledge_base import RULES, CATEGORIES, CONDITION_ALIASES

CATS = ["diet_nutrition", "physical_activity", "sleep_rest", "general_wellness"]
FORBIDDEN = ["medicine", "medication", "tablet", "dosage", " mg", "antibiotic", "paracetamol",
             "ibuprofen", "prescri", "fasting", "detox"]
OTHER_MEMBERS = ["vaccin", "screening", "check-up", "checkup", "follow-up", "follow up", "appointment",
                 "see a doctor", "visit a doctor", "hospital", "emergency", "specialist"]


def text(out):
    return json.dumps(out["categories"]).lower()


def make(condition="hypertension", symptoms=("headache",), risk="low"):
    return {"assessment_id": "A1", "predicted_condition": condition,
            "symptoms": list(symptoms), "risk_category": risk}


class ValidInputTests(unittest.TestCase):
    def test_structure(self):                                         # tests 1, 9
        out = generate_lifestyle_advice(make())
        self.assertEqual(out["component"], "lifestyle_advice")
        self.assertEqual(out["assessment_id"], "A1")
        self.assertEqual(list(out["categories"]), CATS)
        self.assertTrue(out["safety_notice"] and out["limitations"])
        for cat in CATS:
            self.assertTrue(out["categories"][cat], cat)
            for item in out["categories"][cat]:
                self.assertTrue(item["title"] and item["advice"] and item["reason"])

    def test_child_receives_age_appropriate_sleep_advice(self):
        assessment = make()
        assessment["age"] = 12

        out = generate_lifestyle_advice(assessment)
        sleep_items = out["categories"]["sleep_rest"]

        sleep_item = next(
            item for item in sleep_items
            if item["rule_id"] == "sleep_adequate"
        )

        self.assertIn("parent or guardian", sleep_item["advice"])
        self.assertNotIn("most adults", sleep_item["advice"].lower())
        self.assertEqual(out["metadata"]["patient_age_received"], 12)

    def test_adult_retains_adult_sleep_advice(self):
        assessment = make()
        assessment["age"] = 25

        out = generate_lifestyle_advice(assessment)
        sleep_items = out["categories"]["sleep_rest"]

        sleep_item = next(
            item for item in sleep_items
            if item["rule_id"] == "sleep_adequate"
        )

        self.assertIn("most adults", sleep_item["advice"].lower())
        self.assertEqual(out["metadata"]["patient_age_received"], 25)

    def test_missing_age_uses_neutral_sleep_advice(self):
        out = generate_lifestyle_advice(make())

        sleep_items = out["categories"]["sleep_rest"]

        sleep_item = next(
            item for item in sleep_items
            if item["rule_id"] == "sleep_adequate"
        )

        self.assertNotIn("most adults", sleep_item["advice"].lower())
        self.assertIn("individual needs", sleep_item["advice"])
        self.assertIsNone(out["metadata"]["patient_age_received"])


    def test_relevance_differs_per_assessment(self):                  # test 10
        a = generate_lifestyle_advice(make("hypertension", ["headache"], "low"))
        b = generate_lifestyle_advice(make("gastroenteritis", ["diarrhea", "nausea"], "low"))
        self.assertIn("salt", text(a))
        self.assertNotIn("salt", text(b))
        self.assertIn("easily digestible", text(b))
        self.assertNotEqual(a["categories"], b["categories"])

    def test_infection_suggests_rest_not_exercise(self):
        out = generate_lifestyle_advice(make("influenza", ["fever", "cough"], "low"))
        self.assertEqual(out["metadata"]["activity_mode"], "hold")
        self.assertIn("avoid exercise", text(out))

    def test_symptom_based_advice_for_unknown_condition(self):
        out = generate_lifestyle_advice(make("unknown illness", ["fever"], "low"))
        self.assertIn("fluids", text(out))
        self.assertFalse(out["metadata"]["fallback_used"])

    def test_no_duplicate_advice(self):
        out = generate_lifestyle_advice(make("influenza", ["fever", "cough", "fatigue"], "moderate"))
        ids = [i["rule_id"] for c in CATS for i in out["categories"][c]]
        self.assertEqual(len(ids), len(set(ids)))
        for c in CATS:
            self.assertLessEqual(len(out["categories"][c]), 5)


class RobustnessTests(unittest.TestCase):
    def test_missing_or_invalid_input_never_crashes(self):            # tests 2, 12
        bad_inputs = [None, {}, [], "text", 42, {"symptoms": 5}, {"risk_category": ["x"]},
                      {"predicted_condition": 123, "symptoms": [None, 1]}, {"symptoms": {"a": 1}}]
        for bad in bad_inputs:
            with self.subTest(bad=bad):
                out = generate_lifestyle_advice(bad)
                self.assertEqual(list(out["categories"]), CATS)
                self.assertTrue(all(out["categories"][c] for c in CATS))
                self.assertTrue(out["metadata"]["fallback_used"])      # test 11

    def test_unknown_condition(self):                                 # test 3
        out = generate_lifestyle_advice(make("zorbitis"))
        self.assertIsNone(out["metadata"]["condition_recognised"])
        self.assertIn("could not be determined", out["limitations"])
        self.assertTrue(all(out["categories"][c] for c in CATS))

    def test_missing_symptoms(self):                                  # test 4
        out = generate_lifestyle_advice({"predicted_condition": "diabetes", "risk_category": "low"})
        self.assertTrue(any("Symptoms are missing" in n for n in out["metadata"]["input_notes"]))
        self.assertIn("sugar", text(out))

    def test_missing_or_unknown_risk_is_cautious(self):               # test 5
        for a in ({"predicted_condition": "asthma"}, {"predicted_condition": "asthma", "risk_category": "banana"}):
            with self.subTest(a=a):
                out = generate_lifestyle_advice(a)
                self.assertEqual(out["metadata"]["risk_category_received"], "unknown")
                self.assertIn(out["metadata"]["activity_mode"], ("light", "hold"))
                self.assertNotIn("most days", text(out))

    def test_alternative_field_names_and_string_symptoms(self):
        out = generate_lifestyle_advice({"id": 7, "disease": {"name": "Flu"}, "symptoms": "Fever, Cough", "risk_level": "Medium"})
        self.assertEqual(out["assessment_id"], "7")
        self.assertEqual(out["metadata"]["condition_recognised"], "influenza")
        self.assertEqual(out["metadata"]["risk_category_received"], "moderate")


class RiskAwareTests(unittest.TestCase):
    def test_low_risk(self):                                          # test 6
        out = generate_lifestyle_advice(make("diabetes", ["thirst"], "low"))
        self.assertEqual(out["metadata"]["activity_mode"], "regular")
        self.assertFalse(out["metadata"]["high_caution"])

    def test_moderate_risk(self):                                     # test 7
        out = generate_lifestyle_advice(make("diabetes", ["thirst"], "moderate"))
        self.assertEqual(out["metadata"]["activity_mode"], "light")
        self.assertNotIn("brisk", text(out))

    def test_high_risk_activity_safety(self):                         # tests 8, 13
        for risk in ("high", "HIGH", "critical", "severe"):
            with self.subTest(risk=risk):
                out = generate_lifestyle_advice(make("diabetes", ["thirst"], risk))
                self.assertEqual(out["metadata"]["risk_category_received"], "high")
                pa = json.dumps(out["categories"]["physical_activity"]).lower()
                self.assertIn("avoid strenuous", pa)
                for word in ("brisk", "cycling", "swimming", "most days"):
                    self.assertNotIn(word, pa)
                self.assertIn("seek appropriate medical evaluation", out["safety_notice"])
                self.assertEqual(len(out["categories"]["physical_activity"]), 1)

    def test_high_risk_notice_not_main_solution(self):
        out = generate_lifestyle_advice(make("hypertension", ["headache"], "high"))
        self.assertIn("should not delay or replace", out["safety_notice"])

    def test_red_flag_symptom_restricts_exercise_without_changing_risk(self):
        out = generate_lifestyle_advice(make("common cold", ["chest pain"], "low"))
        self.assertTrue(out["metadata"]["high_caution"])
        self.assertEqual(out["metadata"]["risk_category_received"], "low")   # risk not redefined
        self.assertEqual(out["metadata"]["activity_mode"], "hold")
        self.assertNotIn("brisk", text(out))


class SafetyAndOwnershipTests(unittest.TestCase):
    def test_knowledge_base_integrity(self):
        ids = [r.id for r in RULES]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertEqual({r.category for r in RULES}, set(CATEGORIES))
        self.assertTrue(all(r.activity_mode for r in RULES if r.category == "physical_activity"))

    def test_no_medication_or_other_member_content(self):             # test 14
        for condition in [None, "unknown"] + list(CONDITION_ALIASES):
            for risk in ("low", "moderate", "high", None):
                with self.subTest(condition=condition, risk=risk):
                    out = generate_lifestyle_advice(
                        {"predicted_condition": condition, "symptoms": ["fever", "cough"], "risk_category": risk})
                    body = text(out)
                    for word in FORBIDDEN + OTHER_MEMBERS:
                        self.assertNotIn(word, body)
                    self.assertFalse(re.search(r"\bcures?\b", body))
                    self.assertEqual(set(out["categories"]), set(CATS))


if __name__ == "__main__":
    unittest.main()
