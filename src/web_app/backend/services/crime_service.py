"""Translate Gold-layer aggregates into the existing React data contract."""

from collections import defaultdict
from contextlib import contextmanager
from typing import Callable, ContextManager
from datetime import date, datetime, timezone

from database import DatabaseUnavailable, get_connection
from repositories.crime_repository import CrimeRepository
from schemas.dashboard import (
    CrimeFilters, CrimeMetadata, DashboardData, DashboardSummary,
    CrimeCategory, CrimeLocation, CategoryMonthlyTrend, GeographicComparison,
    DataCoverage, ReportingPeriod, PoliceForce, Neighbourhood,
)

MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun",
          "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")


class ReportingPeriodUnavailable(ValueError):
    """The requested reporting month has not been published."""


def shift_month(period: date, offset: int) -> date:
    month_index = period.year * 12 + period.month - 1 + offset
    year, month = divmod(month_index, 12)
    return date(year, month + 1, 1)


def as_date(value) -> date:
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    return date.fromisoformat(str(value))


def utc_iso(value) -> str | None:
    if value is None:
        return None
    if not isinstance(value, datetime):
        value = datetime.fromisoformat(str(value))
    # ADF writes completed_at using SYSUTCDATETIME().
    if value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc).isoformat()


def force_name(force_id: str) -> str:
    if force_id == "metropolitan":
        return "Metropolitan Police Service"
    if force_id == "city-of-london":
        return "City of London"
    # Gold contains the force ID, not its official display-name directory.
    return force_id.replace("-", " ").title()


def month_change(current: int, previous: int | None) -> float | None:
    if previous is None or previous == 0:
        return None
    return (current - previous) / previous * 100


def map_locations(rows: list[tuple]) -> list[CrimeLocation]:
    return [
        CrimeLocation(
            street=name or (f"Location {street_id}" if street_id is not None else "Unnamed location"),
            streetId=str(street_id) if street_id is not None else "",
            latitude=float(latitude),
            longitude=float(longitude),
            count=int(count),
        )
        for street_id, name, latitude, longitude, count in rows
    ]


class CrimeService:
    def __init__(self, repository: CrimeRepository):
        self.repository = repository

    def metadata(self) -> CrimeMetadata:
        history = self.repository.completed_periods()
        months_by_year: dict[int, list[int]] = defaultdict(list)

        for raw_period, _ in history:
            period = as_date(raw_period)
            if period.month not in months_by_year[period.year]:
                months_by_year[period.year].append(period.month)

        for months in months_by_year.values():
            months.sort()

        regions: set[str] = set()
        forces: dict[str, PoliceForce] = {}
        neighbourhoods: dict[tuple[str, str], Neighbourhood] = {}

        for region, force_id, neighbourhood_id in self.repository.geography():
            if not region or not force_id:
                continue
            regions.add(region)
            if force_id in forces and forces[force_id].region != region:
                raise DatabaseUnavailable("Inconsistent region assignment in the reporting data.")
            forces[force_id] = PoliceForce(id=force_id, name=force_name(force_id), region=region)
            if neighbourhood_id:
                # IDs are local to a force; the frontend filters them by force.
                neighbourhoods[(force_id, neighbourhood_id)] = Neighbourhood(
                    id=neighbourhood_id, name=neighbourhood_id, forceId=force_id,
                )

        latest = None
        completed_at = None
        if history:
            raw_period, timestamp = max(history, key=lambda row: as_date(row[0]))
            period = as_date(raw_period)
            latest = ReportingPeriod(year=period.year, month=period.month)
            completed_at = utc_iso(timestamp)

        return CrimeMetadata(
            years=sorted(months_by_year),
            monthsByYear=dict(months_by_year),
            categories=sorted({row[0] for row in self.repository.categories() if row[0]}),
            latest=latest,
            regions=sorted(regions),
            forces=sorted(forces.values(), key=lambda force: (force.name, force.id)),
            neighbourhoods=sorted(neighbourhoods.values(), key=lambda n: (n.forceId, n.name, n.id)),
            completedAt=completed_at,
        )

    def dashboard(self, filters: CrimeFilters) -> DashboardData:
        current = date(filters.year, filters.month, 1)
        previous = shift_month(current, -1)
        start = shift_month(current, -11)
        end = shift_month(current, 1)
        completed = {as_date(row[0]) for row in self.repository.completed_periods(start, end)}
        if current not in completed:
            raise ReportingPeriodUnavailable("The requested reporting month is not completed.")

        monthly_totals: dict[date, int] = defaultdict(int)
        categories: dict[str, int] = defaultdict(int)
        region_counts: dict[date, dict[str, int]] = defaultdict(lambda: defaultdict(int))
        force_counts: dict[date, dict[str, int]] = defaultdict(lambda: defaultdict(int))

        # SQL supplies grouped counts. The service shapes them into chart series,
        # totals and comparisons without retrieving individual crime records.
        for raw_period, region, force_id, category, count in self.repository.breakdown(filters, start, end):
            period, count = as_date(raw_period), int(count)
            if period not in completed:
                raise DatabaseUnavailable("Reporting periods changed during the request.")
            monthly_totals[period] += count
            if period == current and category:
                categories[category] += count
            if region:
                region_counts[period][region] += count
            if force_id:
                force_counts[period][force_id] += count

        total, mapped, streets, regions, forces, neighbourhoods = (
            int(value) for value in self.repository.coverage(filters, current, end)
        )
        if total != monthly_totals[current] or sum(categories.values()) != total:
            raise DatabaseUnavailable("Reporting aggregates are inconsistent; retry the request.")

        previous_total = monthly_totals[previous] if previous in completed else None

        category_rows = [
            CrimeCategory(category=category, count=count)
            for category, count in sorted(categories.items(), key=lambda row: (-row[1], row[0]))
            if count > 0
        ]

        def comparisons(counts, display_name):
            return [
                GeographicComparison(
                    id=key,
                    name=display_name(key),
                    count=count,
                    change=month_change(count, counts[previous].get(key, 0) if previous in completed else None),
                )
                for key, count in sorted(counts[current].items(), key=lambda row: (-row[1], row[0]))
                if count > 0
            ]

        trend = [
            CategoryMonthlyTrend(
                year=period.year,
                month=period.month,
                label=f"{MONTHS[period.month - 1]} {str(period.year)[-2:]}",
                count=monthly_totals[period] if period in completed else None,
            )
            for period in (shift_month(start, index) for index in range(12))
        ]

        top_street = self.repository.top_street(filters, current, end)
        top_location = None
        if top_street:
            street_id, street_name, _ = top_street
            top_location = street_name or f"Location {street_id}"

        return DashboardData(
            summary=DashboardSummary(
                totalCrimes=total,
                topCategory=category_rows[0].category if category_rows else None,
                topLocation=top_location,
                uniqueStreets=streets,
                previousMonthCrimes=previous_total,
                monthOnMonthChange=month_change(total, previous_total),
                mappedCrimes=mapped,
            ),
            categories=category_rows,
            locations=map_locations(self.repository.locations(filters, current, end, top_only=True)),
            monthlyTrend=trend,
            regionalComparison=comparisons(region_counts, lambda key: key),
            forceComparison=comparisons(force_counts, force_name),
            coverage=DataCoverage(
                regionsWithRecords=regions,
                forcesWithRecords=forces,
                neighbourhoodsWithRecords=neighbourhoods,
                mappedCrimes=mapped,
                totalCrimes=total,
            ),
        )

    def hotspots(self, filters: CrimeFilters) -> list[CrimeLocation]:
        current = date(filters.year, filters.month, 1)
        end = shift_month(current, 1)
        completed = {as_date(row[0]) for row in self.repository.completed_periods(current, end)}
        if current not in completed:
            raise ReportingPeriodUnavailable("The requested reporting month is not completed.")
        return map_locations(self.repository.locations(filters, current, end))

    def check_ready(self) -> None:
        self.repository.check_ready()


@contextmanager
def open_crime_service():
    """Open and close the connection in the synchronous route worker."""
    with get_connection() as connection:
        yield CrimeService(CrimeRepository(connection))


CrimeServiceFactory = Callable[[], ContextManager[CrimeService]]

def get_crime_service() -> CrimeServiceFactory:
    """Return a factory without opening SQL until query validation has passed."""
    return open_crime_service
