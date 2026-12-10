
import json

from azure.identity import ManagedIdentityCredential
from azure.storage.blob import BlobServiceClient, ContentSettings
from azure.core.exceptions import ResourceExistsError

from .config import logger, BRONZE_CONTAINER_NAME, ACCOUNT_URL


credential = ManagedIdentityCredential()

blob_service_client = BlobServiceClient(
    ACCOUNT_URL, credential=credential
)

container_client = blob_service_client.get_container_client(
    BRONZE_CONTAINER_NAME
)


def check_container_client():

    if not container_client.exists():

        try:
            container_client.create_container()
            logger.info(f"Created container: {BRONZE_CONTAINER_NAME}")

        except ResourceExistsError:
            pass

    return container_client


def get_neighbourhood_blob(force_id, neighbourhood_id, year, month):

    blob_name = (
        f"police-force/{force_id}/{year}/{month}/"
        f"{neighbourhood_id}.json"
    )

    return container_client.get_blob_client(blob_name)


def upload_blob_data(policeforce, neighbourhood_id, data, year, month):

    if not isinstance(data, list):
        raise ValueError("Crime data must be a list")

    blob_client = get_neighbourhood_blob(
        policeforce, neighbourhood_id, year, month
    )

    blob_client.upload_blob(
        json.dumps(data, separators=(",", ":")),
        overwrite=True,
        content_settings=ContentSettings(
            content_type="application/json"
        )
    )

    logger.info(f"Uploaded: {blob_client.blob_name}")


def on_injection_completion(policeforce, year, month):

    blob_name = (
        f"police-force/{policeforce}/{year}/{month}/_MARK_SUCCESS"
    )

    blob_client = container_client.get_blob_client(blob_name)

    blob_client.upload_blob("", overwrite=True)

    logger.info(
        f"Ingestion completed: {policeforce}/{year}/{month}"
    )


def blob_exists(policeforce, year, month):

    blob_name = (
        f"police-force/{policeforce}/{year}/{month}/_MARK_SUCCESS"
    )

    return container_client.get_blob_client(blob_name).exists()


def get_container_client():

    return check_container_client()
