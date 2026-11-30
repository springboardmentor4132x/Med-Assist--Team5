# MedAssist AI – Module 5 – Member 3: Lifestyle Advice

```
backend/   Python module, tests, sample-export script
frontend/  Static demo page that displays the module's output (open index.html)
```

**Important:** no project repository was available when this was written, so the module is
self-contained (pure Python, no third-party dependencies) with a documented input shape.
It has NOT been tested inside your real project. Member 5 must wire it in.

## Run the tests
```
cd backend
python -m unittest discover -s tests -v        # (or: pip install pytest && pytest)
```

## Try it
```
cd backend
python -c "import json; from app.modules.recommendation.lifestyle_advice import generate_lifestyle_advice as g; print(json.dumps(g({'predicted_condition':'Influenza','symptoms':['fever','cough'],'risk_category':'moderate'}), indent=2))"
python scripts/export_samples.py     # refreshes frontend/sample_responses.js
```
Then open `frontend/index.html` in a browser.

## Where to put it in your project
Copy `backend/app/modules/recommendation/lifestyle_advice/` into your project's backend
(e.g. `app/modules/recommendation/`) and adjust the import path if needed.

## Files (inside lifestyle_advice/)
| File | Job |
|---|---|
| `input_handler.py` | Cleans/validates the assessment (field aliases, never raises) |
| `knowledge_base.py` | All advice as data (`RULES`), condition aliases, safety lists |
| `generator.py` | Selects rules; applies risk-aware activity logic |
| `formatter.py` | Builds the output dict, safety notice, limitations |
| `service.py` | The one public function `generate_lifestyle_advice(assessment)` |

## Integration (for Member 5)
```python
from app.modules.recommendation.lifestyle_advice import generate_lifestyle_advice
lifestyle = generate_lifestyle_advice({
    "assessment_id": "A-1001",
    "predicted_condition": "Hypertension",   # aliases: predicted_disease, disease, condition
    "symptoms": ["headache", "dizziness"],   # list or comma-separated string
    "risk_category": "moderate",             # aliases: risk_level, risk  (low/moderate/high)
})
```
Returns a plain dict (JSON-serialisable): `component`, `assessment_id`, `categories`
(`diet_nutrition`, `physical_activity`, `sleep_rest`, `general_wellness`), `safety_notice`,
`limitations`, `metadata`. It never raises. In FastAPI:
```python
@router.post("/lifestyle")
def lifestyle_endpoint(payload: dict):
    return generate_lifestyle_advice(payload)
```
If your real field names differ, add them to `FIELD_ALIASES` in `input_handler.py`.

## How it works (simple English)
1. **Input handler** reads condition, symptoms and risk and cleans them (lowercase, aliases, bad data ignored).
2. **Knowledge base** holds every piece of advice as a rule: category, text, reason, and which
   conditions/symptoms it applies to. No advice is hard-coded in if/else blocks.
3. **Generator** picks matching rules (condition-specific first, then symptom-based, then general), removes duplicates, max 5 per category.
4. **Risk awareness:** the risk is only *read*, never calculated. Physical activity has three modes:
   `regular` (low risk), `light` (moderate/unknown risk), `hold` (high risk, red-flag symptoms such as chest pain,
   or conditions/symptoms like fever/influenza). The most restrictive mode wins, and only matching exercise advice is shown.
   In high-caution cases only rules marked `safe_in_high_caution` are shown and the safety notice tells the user to seek medical evaluation.
5. **Fallback:** unknown condition/missing data gives safe general advice plus a limitation note.
6. **Formatter** returns the structured output.

## Medical safety notes (tell your mentor)
- No medicines, doses, treatments, fasting or cure claims. Tests check for these words.
- Advice is general wellness guidance, **not clinically reviewed** and **cites no sources**; `metadata.validation_status` says so.
  A medical reviewer should check `knowledge_base.py` before real use.
- Healthcare recommendations, preventive care and follow-up guidance (Members 1, 2, 4) are not implemented; tests check no such terms appear.

## Add new advice
Add a `_rule(...)` line to `RULES` (unique `id`), and for a new condition add it to `CONDITION_ALIASES`
(optionally `CONDITION_MAX_ACTIVITY`). Run the tests.
