from typing import Annotated

from fastapi import APIRouter, Depends, Query

from schemas.dashboard import CrimeFilters, CrimeLocation
from services.crime_service import CrimeServiceFactory, get_crime_service

router = APIRouter(prefix="/api/crime", tags=["crime"])


@router.get("/hotspots", response_model=list[CrimeLocation])
def get_hotspots(
    filters: Annotated[CrimeFilters, Query()],
    service_factory: Annotated[CrimeServiceFactory, Depends(get_crime_service)],
):
    with service_factory() as service:
        return service.hotspots(filters)
