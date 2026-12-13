"""
LIFESTYLE KNOWLEDGE BASE (Member 3).

All advice lives here as data, not code. To add advice: add one `_rule(...)`
line to RULES (give it a unique id). To support a new condition: add it to
CONDITION_ALIASES (and optionally CONDITION_MAX_ACTIVITY).

IMPORTANT: This is GENERAL wellness guidance written in cautious wording. It
has NOT been reviewed by a clinician and cites no specific medical source.
A medical reviewer should check it before real-world use.
Rules never mention medicines, doses or treatments.
"""
from dataclasses import dataclass
from typing import Optional, Tuple

CATEGORIES = ("diet_nutrition", "physical_activity", "sleep_rest", "general_wellness")

# Activity modes, from least to most restrictive.
ACTIVITY_ORDER = {"regular": 0, "light": 1, "hold": 2}


@dataclass(frozen=True)
class LifestyleRule:
    id: str
    category: str
    title: str
    advice: str
    reason: str
    conditions: Tuple[str, ...] = ()      # canonical condition names; empty = not condition-specific
    symptoms: Tuple[str, ...] = ()        # symptom keywords; empty = not symptom-specific
    safe_in_high_caution: bool = False    # may be shown when risk is high / red-flag symptoms
    activity_mode: Optional[str] = None   # physical_activity rules only: regular / light / hold

    @property
    def is_general(self) -> bool:
        return not self.conditions and not self.symptoms


def _rule(id, category, title, advice, reason, conditions=(), symptoms=(),
          safe=False, mode=None):
    return LifestyleRule(id, category, title, advice, reason,
                         tuple(conditions), tuple(symptoms), safe, mode)


# Canonical condition -> list of names/spellings that may arrive from the predictor.
CONDITION_ALIASES = {
    "diabetes": ("diabetes", "type 2 diabetes", "type 1 diabetes", "diabetes mellitus"),
    "hypertension": ("hypertension", "high blood pressure"),
    "heart disease": ("heart disease", "heart attack", "coronary artery disease", "cardiovascular disease"),
    "asthma": ("asthma", "bronchial asthma"),
    "migraine": ("migraine",),
    "anemia": ("anemia", "anaemia", "iron deficiency anemia"),
    "common cold": ("common cold", "cold", "upper respiratory infection"),
    "influenza": ("influenza", "flu", "viral fever"),
    "gastroenteritis": ("gastroenteritis", "stomach flu", "food poisoning", "gastro"),
    "dengue": ("dengue", "dengue fever"),
    "typhoid": ("typhoid", "typhoid fever"),
    "malaria": ("malaria",),
}

# Most strenuous activity level that is reasonable for a condition (general caution).
CONDITION_MAX_ACTIVITY = {
    "common cold": "light", "migraine": "light", "anemia": "light",
    "hypertension": "light", "heart disease": "light", "asthma": "light",
    "influenza": "hold", "gastroenteritis": "hold", "dengue": "hold",
    "typhoid": "hold", "malaria": "hold",
    # diabetes: no cap (regular gentle activity is generally fine)
}

# Symptom keywords that limit activity even if the condition is unknown.
SYMPTOM_HOLD_ACTIVITY = ("fever", "vomiting", "dizziness", "diarrhea", "diarrhoea", "chills")
SYMPTOM_LIGHT_ACTIVITY = ("fatigue", "weakness", "body ache", "muscle pain", "joint pain", "headache", "sore throat", "cough")

# Red-flag symptoms: advice must stay minimal and not distract from medical evaluation.
CONCERNING_SYMPTOMS = (
    "chest pain", "chest tightness", "shortness of breath", "difficulty breathing",
    "breathlessness", "fainting", "loss of consciousness", "confusion", "seizure",
    "severe headache", "severe abdominal pain", "blood in stool", "blood in urine",
    "vomiting blood", "coughing blood", "palpitations", "slurred speech", "paralysis",
)

RULES = [
    # ------------------------------------------------------------ DIET: general
    _rule("diet_balanced", "diet_nutrition", "Eat a balanced diet",
          "Include a mix of whole grains, protein sources (such as pulses, eggs, fish or lean meat), and healthy fats in regular meals.",
          "A varied diet supports general health and energy.", safe=True),
    _rule("diet_fruit_veg", "diet_nutrition", "Include fruits and vegetables",
          "Try to include a variety of fruits and vegetables across the day.",
          "They provide vitamins, minerals and fibre that support general health.", safe=True),
    _rule("diet_hydration", "diet_nutrition", "Stay hydrated",
          "Drink water regularly through the day unless a healthcare professional has told you to limit fluids.",
          "Adequate hydration supports normal body functions.", safe=True),
    _rule("diet_limit_processed", "diet_nutrition", "Limit processed foods",
          "Reduce packaged snacks, fried foods, sugary drinks and heavily processed foods.",
          "These are often high in salt, sugar and unhealthy fats."),
    # ------------------------------------------------------------ DIET: condition
    _rule("diet_diabetes", "diet_nutrition", "Choose steady, lower-sugar meals",
          "Prefer whole grains and high-fibre foods, eat meals at regular times, and limit sugary drinks and sweets.",
          "General nutrition guidance for diabetes focuses on regular meals and limiting added sugar.", conditions=("diabetes",)),
    _rule("diet_hypertension", "diet_nutrition", "Reduce salt intake",
          "Limit added salt, pickles and salty packaged foods; add more fruits, vegetables and whole grains.",
          "Lower salt intake is commonly advised for people with high blood pressure.", conditions=("hypertension",)),
    _rule("diet_heart", "diet_nutrition", "Choose heart-friendly foods",
          "Prefer vegetables, fruit, whole grains and pulses; limit fried foods, excess salt and fatty processed meats.",
          "A diet lower in salt and unhealthy fats is generally advised for heart health.", conditions=("heart disease",)),
    _rule("diet_anemia", "diet_nutrition", "Include a variety of iron-containing foods",
          "Foods such as leafy greens, pulses and legumes can be part of meals; pairing them with vitamin C fruits may help absorption.",
          "General nutrition guidance for low iron levels.", conditions=("anemia",)),
    _rule("diet_migraine", "diet_nutrition", "Keep meals regular",
          "Avoid skipping meals, keep caffeine moderate, and note any foods that seem to bring on headaches.",
          "Irregular meals are a commonly reported headache trigger.", conditions=("migraine",)),
    _rule("diet_asthma", "diet_nutrition", "Maintain a healthy weight with balanced meals",
          "Focus on a balanced diet with plenty of fruits and vegetables.",
          "General healthy eating supports overall breathing and fitness.", conditions=("asthma",)),
    _rule("diet_infection_fluids", "diet_nutrition", "Take warm fluids and light meals",
          "Sip water, soups or warm fluids often and eat light, easily digestible meals as your appetite allows.",
          "Fluids and light meals are generally well tolerated during infections.",
          conditions=("common cold", "influenza", "dengue", "typhoid", "malaria"), safe=True),
    _rule("diet_gastro", "diet_nutrition", "Sip fluids and choose gentle foods",
          "Take small, frequent sips of fluids and plain, easily digestible foods as tolerated; avoid oily and spicy foods for now.",
          "Fluid loss is common with stomach upset, and gentle foods are easier to digest.", conditions=("gastroenteritis",), safe=True),
    # ------------------------------------------------------------ DIET: symptom
    _rule("diet_sym_nausea", "diet_nutrition", "Eat small, light meals",
          "Try small, frequent portions of plain food and sip fluids slowly.",
          "You reported nausea, vomiting or diarrhea, when large meals can feel uncomfortable.",
          symptoms=("nausea", "vomiting", "diarrhea", "diarrhoea"), safe=True),
    _rule("diet_sym_throat", "diet_nutrition", "Choose soft foods and warm drinks",
          "Warm fluids and soft foods may feel more comfortable on the throat.",
          "You reported a sore throat or cough.", symptoms=("sore throat", "cough")),
    _rule("diet_sym_fever", "diet_nutrition", "Drink extra fluids",
          "Drink fluids regularly through the day, as the body loses more water when you have a fever.",
          "You reported fever or chills.", symptoms=("fever", "chills"), safe=True),
    _rule("diet_sym_constipation", "diet_nutrition", "Add fibre and fluids",
          "Include fibre-rich foods such as vegetables, fruit and whole grains, and drink water regularly.",
          "You reported constipation.", symptoms=("constipation",)),

    # ------------------------------------------------------------ ACTIVITY (mode decides which are shown)
    _rule("act_regular", "physical_activity", "Stay regularly active",
          "If you feel well, aim for moderate activity such as brisk walking, cycling or swimming on most days, building up gradually.",
          "Regular moderate activity supports general health.", mode="regular"),
    _rule("act_break_sitting", "physical_activity", "Avoid sitting for long periods",
          "Stand up and move around for a few minutes every hour if you sit for long stretches.",
          "Prolonged inactivity is linked with poorer general health.", mode="regular"),
    _rule("act_light", "physical_activity", "Keep to gentle activity only",
          "Choose light activity such as slow walking or gentle stretching, stop if you feel worse, and avoid intense exercise.",
          "Your assessment suggests taking care with how much you do.", mode="light"),
    _rule("act_light_no_prolonged_rest", "physical_activity", "Move a little during the day",
          "Short, gentle movement breaks can be better than staying in one position all day, as long as you feel up to it.",
          "Avoiding long periods of inactivity helps general comfort.", mode="light"),
    _rule("act_diabetes", "physical_activity", "Choose steady, low-impact activity",
          "Walking or other gentle regular activity is usually suitable; check with a healthcare professional before starting a new or intense routine.",
          "Gentle regular activity is commonly encouraged for people with diabetes.", conditions=("diabetes",), mode="regular"),
    _rule("act_diabetes_light", "physical_activity", "Check before increasing activity",
          "Keep activity gentle and talk to a healthcare professional before starting or increasing exercise.",
          "Your assessment suggests taking care with how much you do.", conditions=("diabetes",), mode="light"),
    _rule("act_hypertension_light", "physical_activity", "Avoid sudden heavy exertion",
          "Choose gentle activity such as easy walking and avoid heavy lifting or sudden strenuous effort unless a healthcare professional has said it is fine.",
          "Sudden strenuous effort may be unsuitable with high blood pressure.", conditions=("hypertension",), mode="light"),
    _rule("act_heart_light", "physical_activity", "Get professional advice before exercising",
          "Avoid strenuous activity and speak to a healthcare professional about what level of activity is safe for you.",
          "Heart conditions need individual advice about exercise.", conditions=("heart disease",), mode="light"),
    _rule("act_asthma_light", "physical_activity", "Avoid exercising in smoky, dusty or very cold air",
          "Choose gentle activity indoors or in clean air, warm up slowly, and stop if breathing becomes uncomfortable.",
          "Air quality and temperature can affect breathing during activity.", conditions=("asthma",), mode="light"),
    _rule("act_migraine_light", "physical_activity", "Keep activity gentle",
          "Gentle activity such as walking may be fine on good days; avoid intense exercise when you have a headache.",
          "Strenuous effort can worsen headaches for some people.", conditions=("migraine",), mode="light"),
    _rule("act_hold_infection", "physical_activity", "Rest instead of exercising for now",
          "Avoid exercise while you are unwell and return to activity gradually once you feel better.",
          "The body needs energy to recover when you have an acute illness.",
          conditions=("influenza", "gastroenteritis", "dengue", "typhoid", "malaria"), mode="hold"),
    _rule("act_hold_general", "physical_activity", "Avoid strenuous activity for now",
          "Rest rather than exercise for now, and talk to a healthcare professional before starting a new or strenuous routine. Light movement around the home is fine if you feel able.",
          "Your risk level or reported symptoms mean exercise may not be safe or comfortable right now.",
          safe=True, mode="hold"),

    # ------------------------------------------------------------ SLEEP
    _rule("sleep_schedule", "sleep_rest", "Keep a consistent sleep schedule",
          "Go to bed and wake up at about the same time each day, including weekends.",
          "A regular schedule helps the body's sleep rhythm.", safe=True),
    _rule("sleep_adequate", "sleep_rest", "Get enough rest",
          "Most adults need about 7 to 9 hours of sleep; allow rest breaks during the day if you feel tired.",
          "Adequate rest supports recovery and general health.", safe=True),
    _rule("sleep_habits", "sleep_rest", "Build healthy sleep habits",
          "Keep the bedroom dark, quiet and comfortable, avoid screens for an hour before bed, and limit caffeine in the evening.",
          "These habits are commonly suggested for better sleep quality.", safe=True),
    _rule("sleep_infection_rest", "sleep_rest", "Allow extra rest",
          "Give yourself extra time to rest and sleep while you feel unwell.",
          "Rest supports the body while you are ill.",
          conditions=("common cold", "influenza", "gastroenteritis", "dengue", "typhoid", "malaria"), safe=True),
    _rule("sleep_migraine", "sleep_rest", "Keep sleep times regular",
          "Avoid both too little and too much sleep, and keep the same bedtime and wake time.",
          "Irregular sleep is a commonly reported headache trigger.", conditions=("migraine",)),
    _rule("sleep_chronic", "sleep_rest", "Protect your sleep routine",
          "Aim for regular, sufficient sleep as part of looking after your overall health.",
          "Good sleep supports general health in long-term conditions.",
          conditions=("diabetes", "hypertension", "heart disease", "anemia")),
    _rule("sleep_asthma", "sleep_rest", "Keep the bedroom free of dust and smoke",
          "Wash bedding regularly and keep smoke and strong smells out of the bedroom.",
          "Dust and smoke can irritate the airways at night.", conditions=("asthma",)),
    _rule("sleep_sym_fatigue", "sleep_rest", "Listen to your body's need for rest",
          "Plan short rest periods during the day and avoid pushing through tiredness.",
          "You reported fatigue or weakness.", symptoms=("fatigue", "weakness", "tiredness"), safe=True),
    _rule("sleep_sym_insomnia", "sleep_rest", "Wind down before bed",
          "Keep a calming bedtime routine, avoid heavy meals and caffeine late in the day, and get out of bed if you cannot sleep for a long time.",
          "You reported trouble sleeping.", symptoms=("insomnia", "trouble sleeping", "difficulty sleeping")),

    # ------------------------------------------------------------ GENERAL WELLNESS
    _rule("well_hygiene", "general_wellness", "Maintain personal hygiene",
          "Wash your hands with soap and water regularly, especially before eating and after using the toilet; keep your body and clothes clean.",
          "Good hygiene helps reduce the spread of germs.", safe=True),
    _rule("well_monitor", "general_wellness", "Keep track of changes in your health",
          "Note your symptoms, when they started and whether they are getting better or worse.",
          "Tracking changes gives a clearer picture of how you are doing.", safe=True),
    _rule("well_routine", "general_wellness", "Keep a healthy daily routine",
          "Keep regular meal and wake-up times, make time to relax, and avoid smoking and excessive alcohol.",
          "A steady routine supports general wellbeing.", safe=True),
    _rule("well_stress", "general_wellness", "Manage stress",
          "Try simple relaxation such as slow breathing, short breaks, or talking with someone you trust.",
          "Ongoing stress can affect how you feel physically.",
          conditions=("hypertension", "heart disease", "migraine", "diabetes")),
    _rule("well_infection_hygiene", "general_wellness", "Protect people around you",
          "Cover your mouth when coughing or sneezing, use tissues once, and avoid sharing towels and utensils.",
          "Good habits reduce the spread of germs to others.",
          conditions=("common cold", "influenza"), symptoms=("cough", "sneezing", "runny nose"), safe=True),
    _rule("well_gastro_hygiene", "general_wellness", "Be careful with food and water hygiene",
          "Wash hands before preparing or eating food, and use clean, safe drinking water.",
          "Contaminated food or water commonly spreads stomach infections.", conditions=("gastroenteritis", "typhoid"), safe=True),
    _rule("well_migraine_diary", "general_wellness", "Keep a headache diary",
          "Write down when headaches occur and what happened beforehand (food, sleep, stress, screen time).",
          "A diary can help you notice personal patterns.", conditions=("migraine",)),
    _rule("well_asthma_triggers", "general_wellness", "Avoid smoke and dust",
          "Stay away from tobacco smoke, strong fumes and dusty places where possible.",
          "Airborne irritants can bother the airways.", conditions=("asthma",)),
    _rule("well_chronic_routine", "general_wellness", "Keep a regular daily routine",
          "Regular meal, activity and sleep times make it easier to notice changes in how you feel.",
          "A consistent routine helps with day-to-day self-monitoring.",
          conditions=("diabetes", "hypertension", "heart disease", "anemia")),
]
