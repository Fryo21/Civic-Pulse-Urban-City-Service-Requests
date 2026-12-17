from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, model_validator


FilterText = Annotated[str, Field(min_length=1, max_length=200)]
Count = Annotated[int, Field(ge=0)]


class CrimeFilters(BaseModel):
    """Query parameters sent by dashboardService.ts."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    year: int = Field(ge=1900, le=9998)
    month: int = Field(ge=1, le=12)
    region: FilterText = "all"
    force_id: FilterText = "all"
    neighbourhood_id: FilterText = "all"
    category: FilterText = "all"

    @model_validator(mode="after")
    def validate_neighbourhood(self):
        if self.neighbourhood_id != "all" and self.force_id == "all":
            raise ValueError("A neighbourhood must be scoped to a police force.")
        return self


class ReportingPeriod(BaseModel):
    year: int
    month: int


class PoliceForce(BaseModel):
    id: str
    name: str
    region: str


class Neighbourhood(BaseModel):
    id: str
    name: str
    forceId: str


class CrimeMetadata(BaseModel):
    years: list[int]
    monthsByYear: dict[int, list[int]]
    categories: list[str]
    latest: ReportingPeriod | None
    regions: list[str]
    forces: list[PoliceForce]
    neighbourhoods: list[Neighbourhood]
    completedAt: str | None


class DashboardSummary(BaseModel):
    totalCrimes: Count
    topCategory: str | None
    topLocation: str | None
    uniqueStreets: Count
    previousMonthCrimes: Count | None
    monthOnMonthChange: float | None
    mappedCrimes: Count


class CrimeCategory(BaseModel):
    category: str
    count: Count


class CrimeLocation(BaseModel):
    street: str
    latitude: float = Field(ge=-90, le=90, allow_inf_nan=False)
    longitude: float = Field(ge=-180, le=180, allow_inf_nan=False)
    count: Count
    # SQL BIGINT identifiers are strings to preserve precision in JavaScript.
    streetId: str


class CategoryMonthlyTrend(BaseModel):
    month: int
    year: int
    label: str
    count: Count | None


class GeographicComparison(BaseModel):
    id: str
    name: str
    count: Count
    change: float | None


class DataCoverage(BaseModel):
    regionsWithRecords: Count
    forcesWithRecords: Count
    neighbourhoodsWithRecords: Count
    mappedCrimes: Count
    totalCrimes: Count


class DashboardData(BaseModel):
    summary: DashboardSummary
    categories: list[CrimeCategory]
    locations: list[CrimeLocation]
    monthlyTrend: list[CategoryMonthlyTrend]
    regionalComparison: list[GeographicComparison]
    forceComparison: list[GeographicComparison]
    coverage: DataCoverage
