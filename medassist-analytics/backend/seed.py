"""Demo data + admin token. Run: python seed.py  (token: admin-demo-token)"""
from datetime import datetime, timedelta
from app.database import Base, SessionLocal, engine
from app.models import DiseasePrediction, RiskAssessment, SymptomAssessment, User

Base.metadata.create_all(bind=engine)
db = SessionLocal()
now = datetime.utcnow()
db.add_all([User(email="admin@x.com", role="admin", api_token="admin-demo-token"),
            User(email="p@x.com", role="patient", api_token="patient-demo-token")])
for i in range(30):
    t = now - timedelta(days=i)
    db.add(SymptomAssessment(user_id=2, created_at=t))
    if i % 2 == 0: db.add(DiseasePrediction(user_id=2, created_at=t))
    if i % 3 == 0: db.add(RiskAssessment(user_id=2, created_at=t))
db.commit()
print("seeded")
