"""Runs the REAL module on example assessments and writes frontend/sample_responses.js
(so the static frontend demo shows genuine output). Run from the backend folder:
    python scripts/export_samples.py
"""
import json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from app.modules.recommendation.lifestyle_advice import generate_lifestyle_advice

SAMPLES = {
    "Hypertension, low risk": {"assessment_id": "DEMO-001", "predicted_condition": "Hypertension", "symptoms": ["headache", "dizziness"], "risk_category": "low"},
    "Influenza, moderate risk": {"assessment_id": "DEMO-002", "predicted_condition": "Influenza", "symptoms": ["fever", "cough", "fatigue"], "risk_category": "moderate"},
    "Diabetes, high risk": {"assessment_id": "DEMO-003", "predicted_condition": "Diabetes", "symptoms": ["excessive thirst", "blurred vision"], "risk_category": "high"},
    "Unknown condition, missing risk": {"assessment_id": "DEMO-004", "predicted_condition": "Something unlisted", "symptoms": []},
}
data = {name: {"input": inp, "output": generate_lifestyle_advice(inp)} for name, inp in SAMPLES.items()}
out = pathlib.Path(__file__).resolve().parents[2] / "frontend" / "sample_responses.js"
out.write_text("window.SAMPLE_RESPONSES = " + json.dumps(data, indent=2) + ";\n", encoding="utf-8")
print("wrote", out)
