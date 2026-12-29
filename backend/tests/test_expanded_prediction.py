import unittest

from backend.services.expanded_predict import (
    identify_symptom_matches,
    predict_outcome,
)

from backend.services.expanded_disease_knowledge import (
    generate_clinical_explanation,
)


class TestSymptomMatching(unittest.TestCase):

    def test_separates_supported_and_unsupported_symptoms(self):
        matched, unrecognized = identify_symptom_matches([
            "Skin Rash",
            "Runny Nose",
            "Sweating",
            "Swelling",
            "Stomach Pain",
        ])

        self.assertEqual(
            matched,
            ["Skin Rash", "Stomach Pain"]
        )

        self.assertEqual(
            unrecognized,
            ["Runny Nose", "Sweating", "Swelling"]
        )

    def test_supports_json_encoded_symptoms(self):
        matched, unrecognized = identify_symptom_matches(
            '["Skin Rash", "Runny Nose"]'
        )

        self.assertEqual(matched, ["Skin Rash"])
        self.assertEqual(unrecognized, ["Runny Nose"])

    def test_ignores_blank_symptoms(self):
        matched, unrecognized = identify_symptom_matches([
            "   ",
            "Skin Rash",
        ])

        self.assertEqual(matched, ["Skin Rash"])
        self.assertEqual(unrecognized, [])

    def test_rejects_non_list_input(self):
        with self.assertRaises(ValueError):
            identify_symptom_matches(123)

    def test_rejects_non_string_symptom(self):
        with self.assertRaises(ValueError):
            identify_symptom_matches(["fever", 123])


class TestClinicalExplanation(unittest.TestCase):

    def test_explanation_contains_transparent_symptom_information(self):
        patient_data = {
            "symptoms": [
                "Skin Rash",
                "Runny Nose",
            ],
            "model_matched_symptoms": [
                "Skin Rash",
            ],
            "unrecognized_symptoms": [
                "Runny Nose",
            ],
        }

        result = generate_clinical_explanation(
            disease="Test Condition",
            patient_data=patient_data,
            model_score=0.42,
            rank=2,
        )

        self.assertEqual(result["disease"], "Test Condition")
        self.assertEqual(result["rank"], 2)
        self.assertEqual(result["probability"], 0.42)
        self.assertEqual(result["probability_percent"], 42.0)

        self.assertEqual(
            result["confidence_tier"],
            "Experimental model estimate"
        )

        self.assertEqual(
            result["reported_symptoms"],
            ["Skin Rash", "Runny Nose"]
        )

        self.assertEqual(
            result["matched_symptoms"],
            ["Skin Rash"]
        )

        self.assertEqual(
            result["unrecognized_symptoms"],
            ["Runny Nose"]
        )

        self.assertIn(
            "do not establish why",
            result["clinical_reason"]
        )

        self.assertIn(
            "Runny Nose",
            result["clinical_reason"]
        )

    def test_explanation_handles_no_recognized_symptoms(self):
        patient_data = {
            "symptoms": ["Runny Nose"],
            "model_matched_symptoms": [],
            "unrecognized_symptoms": ["Runny Nose"],
        }

        result = generate_clinical_explanation(
            disease="Test Condition",
            patient_data=patient_data,
            model_score=0.25,
        )

        self.assertEqual(result["matched_symptoms"], [])
        self.assertIn(
            "None of the reported symptoms were recognized",
            result["clinical_reason"]
        )

    def test_invalid_model_score_uses_zero(self):
        result = generate_clinical_explanation(
            disease="Test Condition",
            patient_data={},
            model_score="invalid",
        )

        self.assertEqual(result["probability"], 0.0)
        self.assertEqual(result["probability_percent"], 0.0)


class TestExpandedPrediction(unittest.TestCase):

    def test_rejects_non_dictionary_patient_data(self):
        with self.assertRaises(ValueError):
            predict_outcome(None)

    def test_rejects_invalid_age(self):
        with self.assertRaises(ValueError):
            predict_outcome({
                "symptoms": [],
                "age": -1,
            })

    def test_rejects_invalid_gender(self):
        with self.assertRaises(ValueError):
            predict_outcome({
                "symptoms": [],
                "age": 30,
                "gender": "Other",
            })

    def test_rejects_invalid_blood_pressure(self):
        with self.assertRaises(ValueError):
            predict_outcome({
                "symptoms": [],
                "blood_pressure": "Extreme",
            })

    def test_rejects_invalid_cholesterol(self):
        with self.assertRaises(ValueError):
            predict_outcome({
                "symptoms": [],
                "cholesterol_level": "Extreme",
            })

    def test_complete_prediction_workflow(self):
        patient_data = {
            "age": 30,
            "gender": "Male",
            "blood_pressure": "Normal",
            "cholesterol_level": "Normal",
            "duration_days": 2,
            "symptoms": [
                "Skin Rash",
                "Runny Nose",
                "Sweating",
                "Swelling",
                "Stomach Pain",
            ],
        }

        result = predict_outcome(patient_data)

        self.assertIn("prediction", result)
        self.assertIn("primary_prediction", result)
        self.assertIn("top_predictions", result)

        self.assertEqual(
            len(result["top_predictions"]),
            3
        )

        self.assertEqual(
            result["prediction"],
            result["primary_prediction"]["disease"]
        )

        for prediction in result["top_predictions"]:
            self.assertIn("clinical_reason", prediction)
            self.assertIn("confidence_tier", prediction)
            self.assertIn("reported_symptoms", prediction)
            self.assertIn("matched_symptoms", prediction)
            self.assertIn("unrecognized_symptoms", prediction)

            self.assertEqual(
                prediction["confidence_tier"],
                "Experimental model estimate"
            )

            self.assertEqual(
                prediction["reported_symptoms"],
                [
                    "Skin Rash",
                    "Runny Nose",
                    "Sweating",
                    "Swelling",
                    "Stomach Pain",
                ]
            )

            self.assertEqual(
                prediction["matched_symptoms"],
                ["Skin Rash", "Stomach Pain"]
            )

            self.assertEqual(
                prediction["unrecognized_symptoms"],
                ["Runny Nose", "Sweating", "Swelling"]
            )


if __name__ == "__main__":
    unittest.main()
