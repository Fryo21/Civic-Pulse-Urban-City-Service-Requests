import requests
import time
from .config import logger, URL_STREET_LEVEL_CRIME


# =============================================================================
# PIPELINE CONFIGURATION
# =============================================================================

REQUEST_TIMEOUT = 30
RETRY_ATTEMPTS = 5
RETRY_DELAY = 2
REQUEST_INTERVAL = 0.2





# =============================================================================
# CRIME DATA
# =============================================================================

def get_crime_data(year, month, polygon):

    """
    Retrieve street-level crime data for the specified polygon and date.

    Sends the polygon coordinates and requested year and month to the
    Police API. Temporary rate-limit and server errors are retried before
    the request is considered unsuccessful.

    Args:
        year (str): The year for which crime data should be retrieved.
        month (str): The month for which crime data should be retrieved.
        polygon (str): Polygon containing the geographical coordinates
            of the neighbourhood.

    Returns:
        list[dict] | None: Crime records returned by the API if the
        request succeeds; otherwise, None.
    """

    reporting_month = f"{int(year):04d}-{int(month):02d}"

    post_data = {
        "date": reporting_month,
        "poly": polygon
    }

    for attempt in range(1, RETRY_ATTEMPTS + 1):

        try:

            time.sleep(REQUEST_INTERVAL)

            request_crime_data = requests.post(URL_STREET_LEVEL_CRIME, data=post_data, timeout=REQUEST_TIMEOUT)

        except requests.RequestException:

            logger.exception(f"Failed to retrieve crime data. {attempt} /{RETRY_ATTEMPTS}")

            if attempt < RETRY_ATTEMPTS:

                time.sleep(RETRY_DELAY)

            continue

        if request_crime_data.status_code == 200:

            try:
                crime_data = request_crime_data.json()

            except ValueError:
                logger.error("Invalid JSON response")
                return None

            if not isinstance(crime_data, list):
                logger.error("Invalid crime API response")
                return None

            logger.info(
                f"Successfully retrieved {len(crime_data)} crime records"
            )

            return crime_data


        if request_crime_data.status_code == 400:

            logger.error(f"400 Bad Request - Polygon may be invalid or request URL too large")

            return None


        if request_crime_data.status_code == 414:

            logger.error("414 Request URI Too Large - Polygon contains too many coordinates")

            return None

        
        if request_crime_data.status_code == 429:

            try:

                retry_after = request_crime_data.json().get(
                    "retry_after",
                    30
                )

                retry_after = int(retry_after)

            except (ValueError, TypeError, AttributeError):

                retry_after = 30

            logger.warning(
                f"429 Too Many Requests - "
                f"waiting {retry_after}s - "
                f"attempt {attempt}/{RETRY_ATTEMPTS}"
            )

            if attempt < RETRY_ATTEMPTS:

                time.sleep(retry_after)

            continue
            
        if 500 <= request_crime_data.status_code < 600:

            logger.warning(
                f"Server error {request_crime_data.status_code} - "
                f"attempt {attempt}/{RETRY_ATTEMPTS}"
            )


            if attempt < RETRY_ATTEMPTS:

                time.sleep(5)

            continue

        logger.error(f"Unexpected status code {request_crime_data.status_code}")

        return None

    logger.error(f"Failed to retrieve crime data after {RETRY_ATTEMPTS} attempts")

    return None


