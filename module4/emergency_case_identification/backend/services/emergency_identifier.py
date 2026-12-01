"""
MedAssist AI - Module 4: Emergency Case Identification Service.

Rule-based safety screening service that evaluates user-reported symptoms against
a documented list of life-threatening emergency warning indicators.

Design & Clinical Safety Principles:
- Operates completely independently of Machine Learning disease predictions.
- Never provides a confirmed diagnosis, severity score, risk score, or prescription.
- Never guarantees user safety when no predefined warning symptom matches.
- Rules are explicitly documented for review by qualified healthcare professionals.
"""

from __future__ import annotations

from dataclasses import dataclass
import re
from typing import Any, Dict, List, Tuple

MAX_SYMPTOMS_COUNT = 50
MAX_SYMPTOM_LENGTH = 200

EMERGENCY_ALERT_MESSAGE = (
    "Potential emergency symptoms detected. Seek immediate medical attention "
    "or contact local emergency services."
)

NO_EMERGENCY_MESSAGE = (
    "No predefined emergency warning symptoms were identified. "
    "This does not rule out a medical emergency."
)

SAFETY_NOTICE = (
    "Do not delay urgent medical care while using this system. "
    "This rule-based screening check does not provide a confirmed diagnosis, "
    "prescribe medicines or treatments, or replace professional medical evaluation."
)

_NEGATION_PREFIX_RE = re.compile(
    r"^(?:no|not|without|denies|denied|negative\s+for|never\s+had)\s+"
)
_WHITESPACE_RE = re.compile(r"\s+")
_HAS_LETTER_RE = re.compile(r"[a-zA-Z]")


@dataclass(frozen=True)
class EmergencyRule:
    """Documented clinical red-flag rule for emergency case identification."""

    rule_id: str
    warning_symptom: str
    category: str
    clinical_rationale: str
    aliases: Tuple[str, ...]


# Documented emergency warning rules suitable for review by a healthcare professional.
EMERGENCY_WARNING_RULES: Tuple[EmergencyRule, ...] = (
    EmergencyRule(
        rule_id="EMG-RESP-01",
        warning_symptom="Severe difficulty breathing",
        category="Respiratory / Airway",
        clinical_rationale=(
            "Acute dyspnea or airway compromise may indicate respiratory failure, "
            "pulmonary embolism, severe asthma exacerbation, or anaphylaxis."
        ),
        aliases=(
            "severe difficulty breathing",
            "difficulty breathing",
            "severe shortness of breath",
            "shortness of breath",
            "cannot breathe",
            "can't breathe",
            "unable to breathe",
            "struggling to breathe",
            "gasping for air",
            "respiratory distress",
            "choking",
        ),
    ),
    EmergencyRule(
        rule_id="EMG-CARD-01",
        warning_symptom="Severe chest pain",
        category="Cardiovascular",
        clinical_rationale=(
            "Acute or severe chest pain may indicate myocardial infarction, "
            "aortic dissection, pulmonary embolism, or tension pneumothorax."
        ),
        aliases=(
            "severe chest pain",
            "chest pain",
            "crushing chest pain",
            "chest tightness",
            "chest pressure",
            "pain radiating to arm",
            "pain radiating to jaw",
        ),
    ),
    EmergencyRule(
        rule_id="EMG-NEUR-01",
        warning_symptom="Loss of consciousness",
        category="Neurological / Circulation",
        clinical_rationale=(
            "Syncope, unresponsiveness, or loss of consciousness requires urgent "
            "evaluation for cardiac arrhythmia, shock, stroke, or hypoglycemia."
        ),
        aliases=(
            "loss of consciousness",
            "unconscious",
            "unconsciousness",
            "passed out",
            "fainting",
            "unresponsive",
            "syncope",
        ),
    ),
    EmergencyRule(
        rule_id="EMG-STRK-01",
        warning_symptom="Sudden facial drooping",
        category="Cerebrovascular (Stroke Warning)",
        clinical_rationale=(
            "Acute facial asymmetry is a primary FAST stroke indicator requiring "
            "time-critical emergency neurological assessment."
        ),
        aliases=(
            "sudden facial drooping",
            "facial drooping",
            "face drooping",
            "one side of face drooping",
            "facial asymmetry",
            "facial weakness",
        ),
    ),
    EmergencyRule(
        rule_id="EMG-STRK-02",
        warning_symptom="Sudden difficulty speaking",
        category="Cerebrovascular (Stroke Warning)",
        clinical_rationale=(
            "Sudden dysarthria, aphasia, or slurred speech is a primary FAST stroke "
            "indicator requiring immediate emergency medical care."
        ),
        aliases=(
            "sudden difficulty speaking",
            "difficulty speaking",
            "slurred speech",
            "trouble speaking",
            "unable to speak",
            "sudden confusion",
        ),
    ),
    EmergencyRule(
        rule_id="EMG-HEMO-01",
        warning_symptom="Severe uncontrolled bleeding",
        category="Hemorrhage / Trauma",
        clinical_rationale=(
            "Uncontrolled or profuse bleeding risks hypovolemic shock and requires "
            "immediate emergency hemostasis and resuscitation."
        ),
        aliases=(
            "severe uncontrolled bleeding",
            "uncontrolled bleeding",
            "severe bleeding",
            "heavy bleeding",
            "profuse bleeding",
            "bleeding that will not stop",
            "bleeding that won't stop",
        ),
    ),
    EmergencyRule(
        rule_id="EMG-NEUR-02",
        warning_symptom="Seizures or convulsions",
        category="Neurological",
        clinical_rationale=(
            "Active or new-onset seizures may reflect status epilepticus, CNS infection, "
            "metabolic derangement, or acute intracranial pathology."
        ),
        aliases=(
            "seizure",
            "seizures",
            "convulsion",
            "convulsions",
        ),
    ),
    EmergencyRule(
        rule_id="EMG-STRK-03",
        warning_symptom="Sudden one-sided weakness or numbness",
        category="Cerebrovascular (Stroke Warning)",
        clinical_rationale=(
            "Acute hemiparesis or unilateral numbness is a hallmark stroke warning sign "
            "requiring immediate emergency transport."
        ),
        aliases=(
            "sudden weakness on one side",
            "one-sided weakness",
            "sudden numbness on one side",
            "sudden paralysis",
        ),
    ),
    EmergencyRule(
        rule_id="EMG-ALLG-01",
        warning_symptom="Severe allergic reaction or airway swelling",
        category="Allergic / Airway",
        clinical_rationale=(
            "Lip, tongue, or throat swelling indicates potential anaphylaxis with "
            "rapid risk of airway obstruction."
        ),
        aliases=(
            "severe allergic reaction",
            "anaphylaxis",
            "throat swelling",
            "tongue swelling",
            "swelling of tongue or throat",
            "swelling of throat",
        ),
    ),
    EmergencyRule(
        rule_id="EMG-HEMO-02",
        warning_symptom="Coughing up or vomiting blood",
        category="Hemorrhage / Internal Bleeding",
        clinical_rationale=(
            "Hemoptysis or hematemesis may signal life-threatening pulmonary or "
            "upper gastrointestinal hemorrhage."
        ),
        aliases=(
            "coughing up blood",
            "vomiting blood",
        ),
    ),
    EmergencyRule(
        rule_id="EMG-RESP-02",
        warning_symptom="Bluish lips or skin (cyanosis)",
        category="Respiratory / Hypoxia",
        clinical_rationale=(
            "Central cyanosis indicates critical hypoxemia requiring immediate "
            "oxygenation and emergency stabilization."
        ),
        aliases=(
            "bluish lips",
            "blue lips",
            "cyanosis",
        ),
    ),
    EmergencyRule(
        rule_id="EMG-NEUR-03",
        warning_symptom="Sudden severe headache",
        category="Neurological",
        clinical_rationale=(
            "An abrupt, maximal-intensity ('thunderclap') headache may indicate "
            "subarachnoid hemorrhage or other acute intracranial emergency."
        ),
        aliases=(
            "sudden severe headache",
            "thunderclap headache",
            "worst headache of life",
        ),
    ),
)

# Precompile boundary patterns for safe phrase matching within longer descriptions.
_COMPILED_RULE_PATTERNS: Tuple[
    Tuple[EmergencyRule, Tuple[Tuple[str, re.Pattern[str]], ...]], ...
] = tuple(
    (
        rule,
        tuple(
            (
                alias,
                re.compile(rf"(?<!\w){re.escape(alias)}(?!\w)"),
            )
            for alias in rule.aliases
        ),
    )
    for rule in EMERGENCY_WARNING_RULES
)


def _normalize_symptom_text(raw_symptom: str) -> str:
    """Normalizes whitespace, casing, and trailing sentence punctuation."""
    cleaned = _WHITESPACE_RE.sub(" ", raw_symptom.strip().lower())
    return cleaned.strip(".,;:!?")


def validate_and_normalize_symptoms(symptoms: Any) -> List[str]:
    """
    Validates incoming symptom payload and returns normalized, deduplicated strings.

    Raises ValueError with an actionable message on missing, empty, or malformed items.
    """
    if not isinstance(symptoms, list):
        raise ValueError("Symptoms must be provided as a list of text descriptions.")

    if len(symptoms) == 0:
        raise ValueError(
            "At least one symptom must be provided for emergency identification."
        )

    if len(symptoms) > MAX_SYMPTOMS_COUNT:
        raise ValueError(
            f"A maximum of {MAX_SYMPTOMS_COUNT} symptoms can be evaluated per request."
        )

    normalized: List[str] = []
    seen = set()

    for index, item in enumerate(symptoms, start=1):
        if not isinstance(item, str):
            raise ValueError(
                f"Symptom at position {index} must be a non-empty text string."
            )

        cleaned = _normalize_symptom_text(item)
        if not cleaned:
            raise ValueError(
                f"Symptom at position {index} cannot be blank."
            )

        if len(cleaned) > MAX_SYMPTOM_LENGTH:
            raise ValueError(
                f"Symptom at position {index} exceeds {MAX_SYMPTOM_LENGTH} characters."
            )

        if not _HAS_LETTER_RE.search(cleaned):
            raise ValueError(
                f"Symptom '{item.strip()}' is invalid. Please provide a descriptive symptom name."
            )

        if cleaned not in seen:
            seen.add(cleaned)
            normalized.append(cleaned)

    if not normalized:
        raise ValueError(
            "At least one valid symptom must be provided for emergency identification."
        )

    return normalized


def _is_negated_match(symptom_text: str, match_start: int) -> bool:
    """Checks if a matched alias is immediately preceded by a negation phrase."""
    prefix = symptom_text[:match_start].strip()
    if not prefix:
        return False
    # Check the tail of the prefix right before the matched phrase
    return bool(
        re.search(
            r"(?:^|\b)(?:no|not|without|denies|denied|negative\s+for)\s*$",
            prefix,
        )
    )


def _match_symptom_against_rules(symptom_text: str) -> List[EmergencyRule]:
    """Matches a single normalized symptom against documented emergency rules."""
    if _NEGATION_PREFIX_RE.match(symptom_text):
        return []

    matched_rules: List[EmergencyRule] = []
    for rule, compiled_aliases in _COMPILED_RULE_PATTERNS:
        for alias, pattern in compiled_aliases:
            if symptom_text == alias:
                matched_rules.append(rule)
                break
            match = pattern.search(symptom_text)
            if match and not _is_negated_match(symptom_text, match.start()):
                matched_rules.append(rule)
                break

    return matched_rules


def identify_emergency_cases(symptoms: Any) -> Dict[str, Any]:
    """
    Evaluates submitted symptoms against the documented emergency warning rules.

    Returns a structured assessment dictionary with emergency flag, level,
    matched symptoms, matched rule metadata, and safety guidance.
    """
    normalized_symptoms = validate_and_normalize_symptoms(symptoms)

    matched_symptoms: List[str] = []
    matched_rules_details: List[Dict[str, str]] = []
    seen_rule_pairs = set()

    for symptom in normalized_symptoms:
        rules_hit = _match_symptom_against_rules(symptom)
        if rules_hit:
            matched_symptoms.append(symptom)
            for rule in rules_hit:
                pair_key = (rule.rule_id, symptom)
                if pair_key not in seen_rule_pairs:
                    seen_rule_pairs.add(pair_key)
                    matched_rules_details.append(
                        {
                            "rule_id": rule.rule_id,
                            "warning_symptom": rule.warning_symptom,
                            "category": rule.category,
                            "clinical_rationale": rule.clinical_rationale,
                            "matched_input": symptom,
                        }
                    )

    emergency_detected = len(matched_symptoms) > 0

    return {
        "emergency_detected": emergency_detected,
        "emergency_level": "URGENT" if emergency_detected else "NONE",
        "submitted_symptoms": normalized_symptoms,
        "matched_symptoms": matched_symptoms,
        "matched_rules": matched_rules_details,
        "message": (
            EMERGENCY_ALERT_MESSAGE if emergency_detected else NO_EMERGENCY_MESSAGE
        ),
        "safety_notice": SAFETY_NOTICE,
    }


def get_documented_emergency_rules() -> List[Dict[str, Any]]:
    """Returns the documented emergency warning rules for clinical review or UI display."""
    return [
        {
            "rule_id": rule.rule_id,
            "warning_symptom": rule.warning_symptom,
            "category": rule.category,
            "clinical_rationale": rule.clinical_rationale,
            "recognized_phrases": list(rule.aliases),
        }
        for rule in EMERGENCY_WARNING_RULES
    ]
