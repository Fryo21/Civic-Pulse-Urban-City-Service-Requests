from typing import Annotated

from fastapi import APIRouter, Depends

from schemas.dashboard import CrimeMetadata
from services.crime_service import CrimeServiceFactory, get_crime_service

router = APIRouter(prefix="/api/crime", tags=["crime"])


@router.get("/metadata", response_model=CrimeMetadata)
def get_metadata(service_factory: Annotated[CrimeServiceFactory, Depends(get_crime_service)]):
    with service_factory() as service:
        return service.metadata()
