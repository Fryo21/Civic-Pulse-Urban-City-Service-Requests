from typing import Annotated

from fastapi import Depends, FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from config import get_settings
from database import DatabaseUnavailable
from routes.dashboard import router as dashboard_router
from routes.hotspots import router as hotspot_router
from routes.metadata import router as metadata_router
from services.crime_service import (
    CrimeServiceFactory, ReportingPeriodUnavailable, get_crime_service,
)

app = FastAPI(title="CivicPulse API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=list(get_settings().cors_origins),
    allow_credentials=False,
    allow_methods=["GET"],
    allow_headers=["Accept", "Content-Type"],
)

app.include_router(metadata_router)
app.include_router(dashboard_router)
app.include_router(hotspot_router)


@app.exception_handler(DatabaseUnavailable)
async def database_unavailable_handler(request: Request, exc: DatabaseUnavailable):
    # Do not expose database names, drivers or internal errors in public responses.
    return JSONResponse(status_code=503, content={"detail": "Reporting data is temporarily unavailable."})


@app.exception_handler(ReportingPeriodUnavailable)
async def unpublished_period_handler(request: Request, exc: ReportingPeriodUnavailable):
    return JSONResponse(status_code=404, content={"detail": str(exc)})


@app.get("/health")
def health_check():
    # Process liveness: does not open or wake the database.
    return {"status": "healthy"}


@app.get("/ready")
def readiness_check(service_factory: Annotated[CrimeServiceFactory, Depends(get_crime_service)]):
    # Database readiness: verifies connectivity and access to both required views.
    with service_factory() as service:
        service.check_ready()
    return {"status": "ready"}
