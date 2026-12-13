"""
ADVICE GENERATION for Lifestyle Advice (Member 3).

Picks rules from the knowledge base using the parsed assessment.
It does NOT calculate risk: the risk is only read and respected.
"""
from dataclasses import dataclass, field
from typing import Dict, List, Optional

from .input_handler import LifestyleInput
from . import knowledge_base as kb

MAX_ITEMS_PER_CATEGORY = 5


@dataclass
class GenerationResult:
    selected: Dict[str, List[kb.LifestyleRule]]
    matched_condition: Optional[str]          # canonical condition, None if unknown
    high_caution: bool
    activity_mode: str
    used_fallback: bool
    notes: List[str] = field(default_factory=list)


def canonical_condition(condition: Optional[str]) -> Optional[str]:
    """Map a free-text condition to a knowledge-base condition (or None)."""
    if not condition:
        return None
    for canonical, names in kb.CONDITION_ALIASES.items():
        if condition == canonical or condition in names:
            return canonical
    return None


def _symptom_hits(symptoms: List[str], keywords) -> bool:
    return any(key in s for s in symptoms for key in keywords)


def _activity_mode(inp: LifestyleInput, condition: Optional[str], high_caution: bool) -> str:
    """Most restrictive of: risk level, red-flag symptoms, condition cap, symptom cap."""
    modes = []
    if high_caution:
        modes.append("hold")
    modes.append({"low": "regular", "moderate": "light"}.get(inp.risk, "light"))  # unknown -> light
    if condition in kb.CONDITION_MAX_ACTIVITY:
        modes.append(kb.CONDITION_MAX_ACTIVITY[condition])
    if _symptom_hits(inp.symptoms, kb.SYMPTOM_HOLD_ACTIVITY):
        modes.append("hold")
    if _symptom_hits(inp.symptoms, kb.SYMPTOM_LIGHT_ACTIVITY):
        modes.append("light")
    return max(modes, key=lambda m: kb.ACTIVITY_ORDER[m])


def _rule_matches(rule: kb.LifestyleRule, condition: Optional[str], symptoms: List[str]) -> bool:
    if rule.is_general:
        return True
    return (condition in rule.conditions) or _symptom_hits(symptoms, rule.symptoms)


def _specificity(rule: kb.LifestyleRule, condition: Optional[str]) -> int:
    """Sort key: condition-specific first, then symptom-specific, then general."""
    if condition and condition in rule.conditions:
        return 0
    return 2 if rule.is_general else 1


def generate(inp: LifestyleInput) -> GenerationResult:
    condition = canonical_condition(inp.condition)
    high_caution = inp.risk == "high" or _symptom_hits(inp.symptoms, kb.CONCERNING_SYMPTOMS)
    mode = _activity_mode(inp, condition, high_caution)

    selected: Dict[str, List[kb.LifestyleRule]] = {c: [] for c in kb.CATEGORIES}
    seen_ids = set()
    for rule in sorted(kb.RULES, key=lambda r: _specificity(r, condition)):
        if rule.id in seen_ids or not _rule_matches(rule, condition, inp.symptoms):
            continue
        if high_caution and not rule.safe_in_high_caution:
            continue                                   # keep advice minimal when risk is high
        if rule.category == "physical_activity" and rule.activity_mode != mode:
            continue                                   # only advice matching the safe activity level
        # Condition-specific "hold" advice replaces the generic hold advice (avoid repetition).
        if rule.id == "act_hold_general" and any(
                r.activity_mode == "hold" for r in selected["physical_activity"]) and not high_caution:
            continue
        if len(selected[rule.category]) < MAX_ITEMS_PER_CATEGORY:
            selected[rule.category].append(rule)
            seen_ids.add(rule.id)

    # Safety net: every category must have at least one item.
    for category in kb.CATEGORIES:
        if not selected[category]:
            fallback = [r for r in kb.RULES if r.category == category and r.is_general
                        and r.safe_in_high_caution and (category != "physical_activity" or r.activity_mode == "hold")]
            selected[category] = fallback[:2]

    personalised = condition is not None or any(
        not r.is_general for rules in selected.values() for r in rules)
    notes = list(inp.warnings)
    if inp.condition and condition is None:
        notes.append("Predicted condition is not in the lifestyle knowledge base, so general advice is used.")
    return GenerationResult(selected, condition, high_caution, mode, not personalised, notes)
