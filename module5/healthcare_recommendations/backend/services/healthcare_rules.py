"""
Module 5 - Member 1: Healthcare Recommendations.

Educational rule-based healthcare guidance.
Not a diagnosis or clinically validated treatment system.
"""

from typing import Dict, List

RECOMMENDATION_TYPE = "healthcare"

MEDICAL_DISCLAIMER = (
    "These are general educational healthcare suggestions, not a diagnosis or "
    "personalized treatment plan. Recommendations have not been clinically validated. "
    "Consult a qualified healthcare professional."
)

# Module 3 prediction name -> internal condition name.
CONDITION_ALIASES: Dict[str, str] = {
    "hypertension": "Hypertension",
    "high blood pressure": "Hypertension",
    "coronary artery disease": "Coronary Artery Disease",
    "heart disease": "Coronary Artery Disease",
    "diabetes mellitus": "Diabetes Mellitus",
    "diabetes": "Diabetes Mellitus",
    "asthma": "Asthma",
    "chronic obstructive pulmonary disease (copd)": "COPD",
    "copd": "COPD",
    "influenza": "Respiratory Infection",
    "flu": "Respiratory Infection",
    "common cold": "Respiratory Infection",
    "covid-19 / acute respiratory syndrome": "Respiratory Infection",
    "covid-19": "Respiratory Infection",
    "pneumonia": "Pneumonia",
    "bronchitis": "Respiratory Infection",
    "sinusitis": "Sinusitis",
    "allergic rhinitis": "Allergic Rhinitis",
    "dengue fever": "Dengue",
    "dengue": "Dengue",
    "malaria": "Malaria",
    "gastroenteritis": "Gastroenteritis",
    "typhoid fever": "Typhoid",
    "urinary tract infection (uti)": "Urinary Tract Infection",
    "uti": "Urinary Tract Infection",
    "osteoporosis": "Osteoporosis",
    "migraine": "Migraine",
    "anemia": "Anemia",
}

# Each entry contains general care / assessment topics, not medication orders.
HEALTHCARE_RULES: Dict[str, List[dict]] = {
    "Hypertension": [
        {
            "title": "Blood pressure review",
            "advice": "Arrange a healthcare professional review to confirm and assess blood pressure readings.",
            "reason": "Blood pressure measurements and overall health context are needed for assessment.",
            "source": "NHS - High blood pressure",
            "source_url": "https://www.nhs.uk/conditions/high-blood-pressure-hypertension/",
        },
        {
            "title": "Discuss cardiovascular health",
            "advice": "Discuss blood pressure readings, other health conditions, and cardiovascular risk factors with a clinician.",
            "reason": "A healthcare professional can review the person's overall risk and care needs.",
            "source": "NHS - High blood pressure",
            "source_url": "https://www.nhs.uk/conditions/high-blood-pressure-hypertension/",
        },
    ],
    "Coronary Artery Disease": [
        {
            "title": "Heart health assessment",
            "advice": "Arrange a medical assessment to review heart-related symptoms and cardiovascular history.",
            "reason": "Heart symptoms and risk factors require professional assessment.",
            "source": "NHS - Coronary heart disease",
            "source_url": "https://www.nhs.uk/conditions/coronary-heart-disease/",
        },
        {
            "title": "Review existing care",
            "advice": "Discuss current heart care, test results, and any new or changing symptoms with your clinician.",
            "reason": "Individual heart care needs depend on symptoms, history, and clinical findings.",
            "source": "NHS - Coronary heart disease",
            "source_url": "https://www.nhs.uk/conditions/coronary-heart-disease/",
        },
    ],
    "Diabetes Mellitus": [
        {
            "title": "Diabetes assessment and monitoring",
            "advice": "Discuss appropriate blood glucose monitoring and diabetes assessment with a healthcare professional.",
            "reason": "Diabetes care and monitoring should be based on individual health needs.",
            "source": "NHS - Diabetes",
            "source_url": "https://www.nhs.uk/conditions/diabetes/",
        },
        {
            "title": "Review diabetes care plan",
            "advice": "If diabetes has already been diagnosed, arrange a review of your care plan and any new symptoms.",
            "reason": "Regular professional reviews help assess ongoing diabetes care.",
            "source": "NHS - Diabetes",
            "source_url": "https://www.nhs.uk/conditions/diabetes/",
        },
    ],
    "Asthma": [
        {
            "title": "Respiratory assessment",
            "advice": "Discuss breathing symptoms with a healthcare professional, especially if symptoms are new, worsening, disturbing sleep, or limiting daily activities.",
            "reason": "Asthma symptoms and breathing difficulties need appropriate assessment.",
            "source": "NHS - Asthma",
            "source_url": "https://www.nhs.uk/conditions/asthma/",
        },
        {
            "title": "Review asthma management",
            "advice": "If asthma is diagnosed, ask your clinician to review your asthma action plan and inhaler technique.",
            "reason": "A healthcare team can explain symptom monitoring and how to manage worsening symptoms.",
            "source": "NHS - Asthma",
            "source_url": "https://www.nhs.uk/conditions/asthma/",
        },
    ],
    "COPD": [
        {
            "title": "Breathing and lung assessment",
            "advice": "Arrange clinical assessment for persistent cough, breathlessness, or changes in breathing.",
            "reason": "Persistent or changing respiratory symptoms may need evaluation.",
            "source": "NHS - COPD",
            "source_url": "https://www.nhs.uk/conditions/chronic-obstructive-pulmonary-disease-copd/",
        },
        {
            "title": "Review respiratory care",
            "advice": "If COPD is diagnosed, discuss symptom changes and your existing respiratory care plan with your healthcare team.",
            "reason": "Respiratory care should be reviewed according to symptoms and individual needs.",
            "source": "NHS - COPD",
            "source_url": "https://www.nhs.uk/conditions/chronic-obstructive-pulmonary-disease-copd/",
        },
    ],
    "Respiratory Infection": [
        {
            "title": "Monitor respiratory symptoms",
            "advice": "Monitor cough, fever, breathing, and how you feel overall. Seek medical advice if symptoms worsen or persist.",
            "reason": "Respiratory infections can have different causes and courses.",
            "source": "NHS - Respiratory tract infections",
            "source_url": "https://www.nhs.uk/conditions/respiratory-tract-infection/",
        },
        {
            "title": "Professional assessment when needed",
            "advice": "Seek professional advice if you feel very unwell, have worsening breathlessness, a persistent fever, or symptoms that are not improving.",
            "reason": "Some respiratory symptoms require clinical assessment.",
            "source": "NHS - Respiratory tract infections",
            "source_url": "https://www.nhs.uk/conditions/respiratory-tract-infection/",
        },
    ],
    "Pneumonia": [
        {
            "title": "Prompt medical assessment",
            "advice": "Contact a healthcare professional for assessment of suspected pneumonia, particularly with fever, cough, chest discomfort, or breathlessness.",
            "reason": "Pneumonia can sometimes cause serious illness and may need medical treatment.",
            "source": "NHS - Pneumonia",
            "source_url": "https://www.nhs.uk/conditions/pneumonia/",
        },
        {
            "title": "Monitor changes",
            "advice": "Monitor breathing, fever, chest symptoms, and general condition. Seek urgent help if symptoms become severe.",
            "reason": "Worsening pneumonia symptoms may require urgent medical care.",
            "source": "NHS - Pneumonia",
            "source_url": "https://www.nhs.uk/conditions/pneumonia/",
        },
    ],
    "Sinusitis": [
        {
            "title": "Review persistent sinus symptoms",
            "advice": "Seek advice from a pharmacist or clinician if sinus symptoms are persistent, recurrent, worsening, or concerning.",
            "reason": "Persistent or worsening sinus symptoms may require professional assessment.",
            "source": "NHS - Sinusitis",
            "source_url": "https://www.nhs.uk/conditions/sinusitis/",
        },
        {
            "title": "Monitor symptom progression",
            "advice": "Monitor facial pain, congestion, fever, and symptom progression. Seek medical advice if symptoms become significantly worse.",
            "reason": "Symptom progression can help determine whether further assessment is needed.",
            "source": "NHS - Sinusitis",
            "source_url": "https://www.nhs.uk/conditions/sinusitis/",
        },
    ],
    "Allergic Rhinitis": [
        {
            "title": "Allergy assessment",
            "advice": "Discuss persistent or disruptive allergy symptoms with a pharmacist or healthcare professional.",
            "reason": "Professional advice can help identify triggers and appropriate management options.",
            "source": "NHS - Allergic rhinitis",
            "source_url": "https://www.nhs.uk/conditions/allergic-rhinitis/",
        },
        {
            "title": "Review possible triggers",
            "advice": "Consider keeping a record of when symptoms occur and possible environmental triggers to discuss during assessment.",
            "reason": "Symptom and trigger history can support a healthcare review.",
            "source": "NHS - Allergic rhinitis",
            "source_url": "https://www.nhs.uk/conditions/allergic-rhinitis/",
        },
    ],
    "Dengue": [
        {
            "title": "Medical evaluation",
            "advice": "Seek medical evaluation for suspected dengue, particularly if fever or other symptoms develop or persist.",
            "reason": "Suspected dengue should be assessed by a healthcare professional.",
            "source": "WHO - Dengue",
            "source_url": "https://www.who.int/news-room/fact-sheets/detail/dengue-and-severe-dengue",
        },
        {
            "title": "Watch for worsening symptoms",
            "advice": "Monitor symptoms closely and seek urgent medical care if your condition worsens or warning symptoms occur.",
            "reason": "Dengue can progress and warning signs need prompt assessment.",
            "source": "WHO - Dengue",
            "source_url": "https://www.who.int/news-room/fact-sheets/detail/dengue-and-severe-dengue",
        },
    ],
    "Malaria": [
        {
            "title": "Prompt diagnostic assessment",
            "advice": "If malaria is suspected, seek prompt medical evaluation and appropriate testing.",
            "reason": "Malaria symptoms can overlap with other illnesses and diagnosis requires professional assessment.",
            "source": "WHO - Malaria",
            "source_url": "https://www.who.int/news-room/fact-sheets/detail/malaria",
        },
        {
            "title": "Report travel and exposure history",
            "advice": "Tell the healthcare professional about recent travel and possible mosquito exposure.",
            "reason": "Exposure history can be relevant to evaluating possible malaria.",
            "source": "WHO - Malaria",
            "source_url": "https://www.who.int/news-room/fact-sheets/detail/malaria",
        },
    ],
    "Gastroenteritis": [
        {
            "title": "Assessment of gastrointestinal symptoms",
            "advice": "Seek professional advice if vomiting or diarrhoea is persistent, severe, or concerning.",
            "reason": "Gastrointestinal symptoms may have different causes and can lead to complications.",
            "source": "NHS - Diarrhoea and vomiting",
            "source_url": "https://www.nhs.uk/conditions/diarrhoea-and-vomiting/",
        },
        {
            "title": "Monitor hydration and symptoms",
            "advice": "Monitor fluid intake, urination, vomiting, diarrhoea, and overall condition. Seek medical advice if you are concerned about dehydration.",
            "reason": "Fluid loss can be a concern during gastrointestinal illness.",
            "source": "NHS - Diarrhoea and vomiting",
            "source_url": "https://www.nhs.uk/conditions/diarrhoea-and-vomiting/",
        },
    ],
    "Typhoid": [
        {
            "title": "Medical assessment and testing",
            "advice": "Seek medical evaluation for suspected typhoid, especially with persistent fever or worsening symptoms.",
            "reason": "Typhoid requires professional assessment and diagnosis.",
            "source": "WHO - Typhoid",
            "source_url": "https://www.who.int/news-room/fact-sheets/detail/typhoid",
        },
        {
            "title": "Provide relevant exposure history",
            "advice": "Tell the clinician about recent travel, food, water, and illness exposure history.",
            "reason": "Exposure history can assist clinical assessment.",
            "source": "WHO - Typhoid",
            "source_url": "https://www.who.int/news-room/fact-sheets/detail/typhoid",
        },
    ],
    "Urinary Tract Infection": [
        {
            "title": "Urinary symptom assessment",
            "advice": "Discuss urinary symptoms with a healthcare professional, particularly if symptoms persist, recur, or worsen.",
            "reason": "Urinary symptoms may need testing and assessment.",
            "source": "NHS - Urinary tract infections",
            "source_url": "https://www.nhs.uk/conditions/urinary-tract-infections-utis/",
        },
        {
            "title": "Seek prompt review for concerning symptoms",
            "advice": "Seek prompt medical advice if urinary symptoms are accompanied by fever, back or side pain, vomiting, or feeling very unwell.",
            "reason": "Some urinary infections can involve the kidneys or require urgent assessment.",
            "source": "NHS - Urinary tract infections",
            "source_url": "https://www.nhs.uk/conditions/urinary-tract-infections-utis/",
        },
    ],
    "Osteoporosis": [
        {
            "title": "Bone health assessment",
            "advice": "Discuss bone health, fracture history, and whether a bone-strength assessment is appropriate with your healthcare professional.",
            "reason": "Bone health assessment depends on personal history and risk factors.",
            "source": "NHS - Osteoporosis",
            "source_url": "https://www.nhs.uk/conditions/osteoporosis/",
        },
        {
            "title": "Review fracture risk",
            "advice": "Discuss falls, previous fractures, and bone-health concerns during a clinical review.",
            "reason": "These details can help a clinician assess bone health needs.",
            "source": "NHS - Osteoporosis",
            "source_url": "https://www.nhs.uk/conditions/osteoporosis/",
        },
    ],
    "Migraine": [
        {
            "title": "Headache assessment",
            "advice": "Discuss recurrent, changing, or disruptive headaches with a healthcare professional.",
            "reason": "Headaches can have different causes and may need assessment.",
            "source": "NHS - Migraine",
            "source_url": "https://www.nhs.uk/conditions/migraine/",
        },
        {
            "title": "Keep a headache record",
            "advice": "Record headache timing, duration, symptoms, and possible triggers to discuss with your clinician.",
            "reason": "A symptom record can help support assessment of recurrent headaches.",
            "source": "NHS - Migraine",
            "source_url": "https://www.nhs.uk/conditions/migraine/",
        },
    ],
    "Anemia": [
        {
            "title": "Blood and anemia assessment",
            "advice": "Discuss possible anemia symptoms with a healthcare professional and ask whether blood testing is appropriate.",
            "reason": "Anemia assessment requires evaluation of symptoms and possible causes.",
            "source": "NHS - Iron deficiency anaemia",
            "source_url": "https://www.nhs.uk/conditions/iron-deficiency-anaemia/",
        },
        {
            "title": "Review underlying causes",
            "advice": "If anemia is confirmed, discuss the possible cause and recommended follow-up with your clinician.",
            "reason": "Care depends on the type and cause of anemia.",
            "source": "NHS - Iron deficiency anaemia",
            "source_url": "https://www.nhs.uk/conditions/iron-deficiency-anaemia/",
        },
    ],
}

# Generic safe recommendations used only when a condition is not mapped.
GENERAL_HEALTHCARE_RULES: List[dict] = [
    {
        "title": "Professional health assessment",
        "advice": "Discuss your symptoms and prediction result with a qualified healthcare professional for an accurate assessment.",
        "reason": "An AI prediction alone cannot confirm a disease or determine the appropriate care.",
        "source": "General educational guidance",
        "source_url": "",
    },
    {
        "title": "Track symptom changes",
        "advice": "Keep a record of symptoms, their duration, and any changes to share with your healthcare professional.",
        "reason": "A symptom history may help during professional assessment.",
        "source": "General educational guidance",
        "source_url": "",
    },
]

UNCERTAIN_PREDICTION_MARKERS = {
    "",
    "unknown",
    "negative",
    "positive",
    "other",
    "other viral or bacterial infections",
    "unclassified",
    "none",
}

# Emergency indicators are handled by the service layer, not routine rule matching.
EMERGENCY_SYMPTOM_MARKERS = {
    "chest pain",
    "chest tightness",
    "difficulty breathing",
    "shortness of breath",
    "severe breathing difficulty",
    "fainting",
    "loss of consciousness",
    "confusion",
    "seizure",
    "slurred speech",
    "paralysis",
    "coughing blood",
    "vomiting blood",
}
