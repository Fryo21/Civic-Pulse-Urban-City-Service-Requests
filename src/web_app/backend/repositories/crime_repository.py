"""Read-only, parameterised T-SQL queries for the published Gold views."""

import logging
from datetime import date

from database import DatabaseUnavailable
from schemas.dashboard import CrimeFilters

logger = logging.getLogger(__name__)

# The database views enforce completed-month publication and column restrictions.
VALID_COORDINATES = """
    f.latitude BETWEEN -90 AND 90
    AND f.longitude BETWEEN -180 AND 180
"""


def scoped_where(filters: CrimeFilters, start: date, end: date) -> tuple[str, list]:
    """Build an inclusive-start/exclusive-end period filter; values are bound."""
    conditions = ["f.reporting_month >= ?", "f.reporting_month < ?"]
    parameters: list = [start, end]

    # Column names are fixed in code; never interpolate request values into SQL.
    for column, value in (
        ("region", filters.region),
        ("extraction_force_id", filters.force_id),
        ("neighbourhood_id", filters.neighbourhood_id),
        ("crime_category", filters.category),
    ):
        if value != "all":
            conditions.append(f"f.{column} = ?")
            parameters.append(value)
    return " AND ".join(conditions), parameters


class CrimeRepository:
    def __init__(self, connection):
        self.connection = connection

    def _rows(self, sql: str, parameters: list | tuple = ()) -> list[tuple]:
        cursor = None
        try:
            cursor = self.connection.cursor()
            if parameters:
                cursor.execute(sql, tuple(parameters))
            else:
                cursor.execute(sql)
            return [tuple(row) for row in cursor.fetchall()]
        except Exception as error:
            logger.warning("Azure SQL read failed: %s", type(error).__name__)
            raise DatabaseUnavailable("Reporting query failed.") from error
        finally:
            if cursor is not None:
                try:
                    cursor.close()
                except Exception:
                    logger.warning("Azure SQL cursor cleanup failed.")

    def check_ready(self) -> None:
        self._rows("SELECT 1")
        self._rows("""
            SELECT TOP (0) reporting_month, crime_category,
              extraction_force_id, neighbourhood_id, region, street_id,
              street_name, latitude, longitude, crime_count
            FROM dbo.vw_published_monthly_crime
        """)
        self._rows("""
            SELECT TOP (0) reporting_month, completed_at
            FROM dbo.vw_completed_crime_months
        """)

    def connection_info(self) -> tuple:
        return self._rows("SELECT DB_NAME(), CURRENT_USER")[0]

    def completed_periods(self, start: date | None = None, end: date | None = None) -> list[tuple]:
        conditions = []
        parameters = []
        if start is not None:
            conditions.append("reporting_month >= ?")
            parameters.append(start)
        if end is not None:
            conditions.append("reporting_month < ?")
            parameters.append(end)
        where = "WHERE " + " AND ".join(conditions) if conditions else ""
        return self._rows(f"""
            SELECT reporting_month, completed_at
            FROM dbo.vw_completed_crime_months
            {where}
            ORDER BY reporting_month
        """, parameters)

    def geography(self) -> list[tuple]:
        return self._rows("""
            SELECT DISTINCT f.region, f.extraction_force_id, f.neighbourhood_id
            FROM dbo.vw_published_monthly_crime AS f
            ORDER BY f.region, f.extraction_force_id, f.neighbourhood_id
        """)

    def categories(self) -> list[tuple]:
        return self._rows("""
            SELECT DISTINCT f.crime_category
            FROM dbo.vw_published_monthly_crime AS f
            WHERE f.crime_category IS NOT NULL
            ORDER BY f.crime_category
        """)

    def breakdown(self, filters: CrimeFilters, start: date, end: date) -> list[tuple]:
        """A compact analytical cube, not individual crime records."""
        where, parameters = scoped_where(filters, start, end)
        return self._rows(f"""
            SELECT f.reporting_month, f.region, f.extraction_force_id,
                f.crime_category, SUM(f.crime_count) AS total
            FROM dbo.vw_published_monthly_crime AS f
            WHERE {where}
            GROUP BY f.reporting_month, f.region, f.extraction_force_id, f.crime_category
        """, parameters)

    def coverage(self, filters: CrimeFilters, start: date, end: date) -> tuple:
        where, parameters = scoped_where(filters, start, end)
        return self._rows(f"""
            WITH scoped AS (
                SELECT f.region, f.extraction_force_id, f.neighbourhood_id,
                    f.street_id, f.latitude, f.longitude, f.crime_count
                FROM dbo.vw_published_monthly_crime AS f
                WHERE {where} AND f.crime_count > 0
            )
            SELECT
                COALESCE(SUM(f.crime_count), 0) AS total,
                COALESCE(SUM(CASE WHEN {VALID_COORDINATES}
                    THEN f.crime_count ELSE CAST(0 AS BIGINT) END), 0) AS mapped,
                COUNT_BIG(DISTINCT CASE WHEN f.street_id > 0 THEN f.street_id END) AS streets,
                COUNT_BIG(DISTINCT f.region) AS regions,
                COUNT_BIG(DISTINCT f.extraction_force_id) AS forces,
                (SELECT COUNT_BIG(*) FROM (
                    SELECT DISTINCT extraction_force_id, neighbourhood_id
                    FROM scoped
                    WHERE extraction_force_id IS NOT NULL AND neighbourhood_id IS NOT NULL
                ) AS neighbourhood_pairs) AS neighbourhoods
            FROM scoped AS f
        """, parameters)[0]

    def top_street(self, filters: CrimeFilters, start: date, end: date) -> tuple | None:
        where, parameters = scoped_where(filters, start, end)
        rows = self._rows(f"""
            SELECT TOP (1) f.street_id, MIN(f.street_name), SUM(f.crime_count) AS total
            FROM dbo.vw_published_monthly_crime AS f
            WHERE {where} AND f.street_id > 0 AND f.crime_count > 0
            GROUP BY f.street_id
            ORDER BY total DESC, f.street_id ASC
        """, parameters)
        return rows[0] if rows else None

    def locations(self, filters: CrimeFilters, start: date, end: date, *, top_only: bool = False) -> list[tuple]:
        where, parameters = scoped_where(filters, start, end)
        # The only SQL fragment varies with a fixed boolean chosen by the service.
        top = "TOP (10)" if top_only else ""
        return self._rows(f"""
            SELECT {top} f.street_id, f.street_name, f.latitude, f.longitude,
                SUM(f.crime_count) AS total
            FROM dbo.vw_published_monthly_crime AS f
            WHERE {where} AND {VALID_COORDINATES} AND f.crime_count > 0
            GROUP BY f.street_id, f.street_name, f.latitude, f.longitude
            ORDER BY total DESC, f.street_id, f.street_name, f.latitude, f.longitude
        """, parameters)
