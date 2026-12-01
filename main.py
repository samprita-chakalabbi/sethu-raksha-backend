import logging
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from .database import init_db, SessionLocal
from .utils.config import settings
from .routes import auth, transactions, fraud, network, cases, dashboard, simulation
from .services.seed import seed_database
from .ml import model as ml

log = logging.getLogger("setu-raksha")
app = FastAPI(title="Setu-Raksha API", version="1.0.0",
              description="Hackathon simulation. Synthetic data only; no real banking systems are connected.")
app.add_middleware(CORSMiddleware, allow_origins=settings.CORS_ORIGINS, allow_credentials=True,
                   allow_methods=["*"], allow_headers=["*"])


@app.on_event("startup")
def startup():
    init_db()
    ml.metrics()  # trains the XGBoost model on synthetic data if no saved model exists
    with SessionLocal() as db:
        seed_database(db)


@app.exception_handler(RequestValidationError)
async def validation_handler(request: Request, exc: RequestValidationError):
    msgs = [f"{'.'.join(str(x) for x in e['loc'][1:])}: {e['msg']}" for e in exc.errors()]
    return JSONResponse(status_code=422, content={"detail": "; ".join(msgs) or "Invalid input"})


@app.exception_handler(Exception)
async def unhandled(request: Request, exc: Exception):
    log.exception("Unhandled error")
    return JSONResponse(status_code=500, content={"detail": "Something went wrong on the server. Check the backend logs."})


for r in (auth, transactions, fraud, network, cases, dashboard, simulation):
    app.include_router(r.router)


@app.get("/api/health")
def health():
    return {"status": "ok", "mode": "simulation", "model": ml.metrics()["model_type"]}
