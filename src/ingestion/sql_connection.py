
import os

from dotenv import load_dotenv
from mssql_python import connect

load_dotenv()

def get_sql_connection():

    host = os.getenv("DB_HOST")
    database = os.getenv("DB_NAME")
    port = os.getenv("DB_PORT", "1433")

    connection_string = (
        f"Server={host},{port};"
        f"Database={database};"
        "Authentication=ActiveDirectoryMSI;"
        "Encrypt=yes;"
        "TrustServerCertificate=no;"
    )

    return connect(connection_string)


def get_stored_boundaries(force_id):

    connection = get_sql_connection()

    try:

        cursor = connection.cursor()

        cursor.execute("""
            SELECT neighbourhood_id, polygon
            FROM dbo.neighbourhood_boundary
            WHERE force_id = ?
            ORDER BY neighbourhood_id
        """, (force_id,))

        boundaries = [
            {
                "neighbourhood_id": row[0],
                "polygon": row[1]
            }
            for row in cursor.fetchall()
        ]

        if not boundaries:
            raise RuntimeError(
                f"No stored boundaries for {force_id}"
            )

        return boundaries

    finally:
        connection.close()


def get_completed_neighbourhoods(force_id, year, month):

    reporting_month = f"{int(year):04d}-{int(month):02d}-01"

    connection = get_sql_connection()

    try:

        cursor = connection.cursor()

        cursor.execute("""
            SELECT neighbourhood_id
            FROM dbo.crime_ingestion_checkpoint
            WHERE reporting_month = ?
              AND force_id = ?
              AND status = 'completed'
        """, (reporting_month, force_id))

        return {row[0] for row in cursor.fetchall()}

    finally:
        connection.close()


def save_checkpoint(
    force_id,
    neighbourhood_id,
    year,
    month,
    status,
    records_ingested=0
):

    reporting_month = f"{int(year):04d}-{int(month):02d}-01"

    connection = get_sql_connection()

    try:

        cursor = connection.cursor()

        cursor.execute("""
            MERGE dbo.crime_ingestion_checkpoint
                WITH (HOLDLOCK) AS target

            USING (
                SELECT
                    CAST(? AS DATE) AS reporting_month,
                    ? AS force_id,
                    ? AS neighbourhood_id,
                    ? AS status,
                    ? AS records_ingested
            ) AS source

            ON target.reporting_month = source.reporting_month
            AND target.force_id = source.force_id
            AND target.neighbourhood_id = source.neighbourhood_id

            WHEN MATCHED THEN
                UPDATE SET
                    status = source.status,
                    records_ingested = source.records_ingested,
                    updated_at = SYSUTCDATETIME(),
                    completed_at = CASE
                        WHEN source.status = 'completed'
                        THEN SYSUTCDATETIME()
                        ELSE NULL
                    END

            WHEN NOT MATCHED THEN
                INSERT (
                    reporting_month,
                    force_id,
                    neighbourhood_id,
                    status,
                    records_ingested,
                    completed_at
                )
                VALUES (
                    source.reporting_month,
                    source.force_id,
                    source.neighbourhood_id,
                    source.status,
                    source.records_ingested,
                    CASE
                        WHEN source.status = 'completed'
                        THEN SYSUTCDATETIME()
                        ELSE NULL
                    END
                );
        """, (
            reporting_month,
            force_id,
            neighbourhood_id,
            status,
            records_ingested
        ))

        connection.commit()

    except Exception:

        connection.rollback()
        raise

    finally:
        connection.close()