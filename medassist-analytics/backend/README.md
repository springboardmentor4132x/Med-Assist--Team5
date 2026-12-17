# MedAssist AI – Module 7, Member 1: Summary Analytics
## Backend
cd backend && pip install -r requirements.txt
python seed.py && uvicorn app.main:app --reload
pytest
Test: curl -H "Authorization: Bearer admin-demo-token" "http://localhost:8000/analytics/summary?start_date=2026-12-01&end_date=2026-12-14"
## Frontend
cd frontend && npm install && npm run dev   (http://localhost:5173)
## Integrating into YOUR project
1. Copy app/routers/analytics.py into your routers folder; include it in your main app.
2. In analytics.py edit the MAPPING block: import your real models and timestamp columns.
3. Replace `require_admin` import with your existing admin dependency; `get_db` with yours.
4. Delete the stand-ins: app/models.py, app/auth.py, app/database.py, seed.py.
