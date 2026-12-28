import pytest

from module4.emergency_case_identification.backend.services.emergency_identifier import (
    identify_emergency_cases,
    get_documented_emergency_rules,
)


@pytest.mark.parametrize(
    "symptom, expected_rule",
    [
        ("severe difficulty breathing", "EMG-RESP-01"),
        ("chest pain", "EMG-CARD-01"),
        ("loss of consciousness", "EMG-NEUR-01"),
        ("facial drooping", "EMG-STRK-01"),
        ("slurred speech", "EMG-STRK-02"),
        ("uncontrolled bleeding", "EMG-HEMO-01"),
        ("seizures", "EMG-NEUR-02"),
        ("one-sided weakness", "EMG-STRK-03"),
        ("anaphylaxis", "EMG-ALLG-01"),
        ("coughing up blood", "EMG-HEMO-02"),
        ("bluish lips", "EMG-RESP-02"),
        ("thunderclap headache", "EMG-NEUR-03"),
    ],
)
def test_emergency_warning_symptoms(symptom, expected_rule):
    result = identify_emergency_cases([symptom])

    assert result["emergency_detected"] is True
    assert result["emergency_level"] == "URGENT"
    assert result["matched_symptoms"]
    assert expected_rule in [
        rule["rule_id"] for rule in result["matched_rules"]
    ]


@pytest.mark.parametrize(
    "symptoms",
    [
        ["no chest pain"],
        ["denies difficulty breathing"],
        ["without slurred speech"],
    ],
)
def test_negated_emergency_phrases_are_not_matched(symptoms):
    result = identify_emergency_cases(symptoms)

    assert result["emergency_detected"] is False
    assert result["emergency_level"] == "NONE"


def test_general_symptoms_do_not_match_specific_emergency_rules():
    result = identify_emergency_cases(
        ["weakness", "dizziness", "fever"]
    )

    assert result["emergency_detected"] is False
    assert result["matched_symptoms"] == []
    assert "does not rule out a medical emergency" in result["message"]


def test_symptom_normalization_and_duplicate_removal():
    result = identify_emergency_cases(
        ["  CHEST PAIN! ", "chest pain"]
    )

    assert result["submitted_symptoms"] == ["chest pain"]
    assert result["emergency_detected"] is True


def test_emergency_phrase_inside_longer_description():
    result = identify_emergency_cases(
        ["I am experiencing chest pain today"]
    )

    assert result["emergency_detected"] is True


@pytest.mark.parametrize(
    "symptoms",
    [
        [],
        None,
        "chest pain",
        [""],
        ["   "],
        [123],
        ["12345"],
    ],
)
def test_invalid_symptom_inputs_are_rejected(symptoms):
    with pytest.raises(ValueError):
        identify_emergency_cases(symptoms)


def test_documented_emergency_rules_are_available():
    rules = get_documented_emergency_rules()

    assert len(rules) == 12
    assert all(rule["rule_id"] for rule in rules)
    assert all(rule["recognized_phrases"] for rule in rules)
