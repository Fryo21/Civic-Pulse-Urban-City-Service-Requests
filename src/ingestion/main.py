
import json

from .extract import get_crime_data
from .registry import get_force_registry
from .config import logger

from .sql_connection import (
    get_stored_boundaries,
    get_completed_neighbourhoods,
    save_checkpoint
)

from .az_storage import (
    upload_blob_data,
    on_injection_completion,
    check_container_client,
    get_neighbourhood_blob
)


def run_ingestion(force_id, year, month):
    """
    Extract monthly crime data for a police force,
    persist records to Bronze and maintain SQL checkpoints.
    """

    year = f"{int(year):04d}"
    month = f"{int(month):02d}"

    configured_forces = {
        force["force_id"] for force in get_force_registry()
    }

    if force_id not in configured_forces:
        raise ValueError(f"Unsupported force: {force_id}")

    check_container_client()

    boundaries = get_stored_boundaries(force_id)
    completed_neighbourhoods = get_completed_neighbourhoods(
        force_id, year, month
    )

    if not boundaries:
        raise RuntimeError(f"No boundaries available for {force_id}")

    total_records = 0
    skipped_neighbourhoods = 0
    successful_neighbourhoods = 0
    failed_neighbourhoods = []

    for neighbourhood in boundaries:

        neighbourhood_id = neighbourhood["neighbourhood_id"]
        polygon = neighbourhood["polygon"]

        try:

            blob = get_neighbourhood_blob(
                force_id, neighbourhood_id, year, month
            )

            blob_available = blob.exists()

            # Skip previously completed neighbourhoods.
            if neighbourhood_id in completed_neighbourhoods and blob_available:

                skipped_neighbourhoods += 1

                logger.info(
                    f"Skipping {force_id}/{neighbourhood_id}"
                )

                continue

            crime_data = None

            # Recover existing data if the checkpoint was not saved.
            if blob_available:

                try:
                    existing_data = json.loads(
                        blob.download_blob().readall()
                    )

                    if isinstance(existing_data, list):
                        crime_data = existing_data

                except (ValueError, UnicodeError):
                    logger.warning(
                        f"Invalid existing blob: {neighbourhood_id}"
                    )

            # Extract and upload only when required.
            if crime_data is None:

                crime_data = get_crime_data(year, month, polygon)

                if crime_data is None:
                    raise RuntimeError("Crime extraction failed")

                upload_blob_data(
                    force_id,
                    neighbourhood_id,
                    crime_data,
                    year=year,
                    month=month
                )

            # Record successful extraction.
            save_checkpoint(
                force_id,
                neighbourhood_id,
                year,
                month,
                status="completed",
                records_ingested=len(crime_data)
            )

            total_records += len(crime_data)
            successful_neighbourhoods += 1

        except Exception:

            failed_neighbourhoods.append(neighbourhood_id)

            logger.exception(
                f"Ingestion failed: {force_id}/{neighbourhood_id}"
            )

            save_checkpoint(
                force_id,
                neighbourhood_id,
                year,
                month,
                status="failed"
            )

    # Mark the force as completed only when all neighbourhoods succeed.
    if not failed_neighbourhoods:
        on_injection_completion(force_id, year, month)

    return {
        "status": "failed" if failed_neighbourhoods else "success",
        "force_id": force_id,
        "year": year,
        "month": month,
        "total_neighbourhoods": len(boundaries),
        "successful_neighbourhoods": successful_neighbourhoods,
        "skipped_neighbourhoods": skipped_neighbourhoods,
        "failed_neighbourhoods": failed_neighbourhoods,
        "records_ingested": total_records
    }
