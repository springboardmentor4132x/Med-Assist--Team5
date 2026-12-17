from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .database import Base, engine
from .routers import analytics

# Remove create_all if your project already manages the schema (e.g. Alembic).
Base.metadata.create_all(bind=engine)

app = FastAPI(title="MedAssist AI")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_methods=["GET"],
    allow_headers=["*"],
)
app.include_router(analytics.router)


@app.get("/health")
def health():
    return {"status": "ok"}
