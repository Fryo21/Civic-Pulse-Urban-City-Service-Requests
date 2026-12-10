import logging
import os 
from dotenv import load_dotenv


load_dotenv()

# storage
STORAGE_ACCOUNT_NAME = os.getenv("STORAGE_ACCOUNT_NAME")
BRONZE_CONTAINER_NAME = os.getenv("BRONZE_CONTAINER_NAME")
QUARANTINE_CONTAINER_NAME = os.getenv("QUARANTINE_CONTAINER_NAME")

REFERENCE_CONTAINER_NAME = os.getenv("REFERENCE_CONTAINER_NAME", "reference")

ACCOUNT_URL = f"https://{STORAGE_ACCOUNT_NAME}.blob.core.windows.net"

# Police API
URL_POLICE_FORCE = os.getenv("URL_POLICE_FORCE")
URL_NEIGHBOURHOODS = os.getenv("URL_NEIGHBOURHOODS")
URL_NEIGHBOURHOOD_BOUNDARY = os.getenv("URL_NEIGHBOURHOOD_BOUNDARY")
URL_STREET_LEVEL_CRIME = os.getenv("URL_STREET_LEVEL_CRIME")
URL_CRIME_STREET_DATE = os.getenv("URL_CRIME_STREET_DATE")

# Pipeline parameters
#YEAR = os.getenv("YEAR")
#MONTH = os.getenv("MONTH")
#SEARCH_FORCE = os.getenv("SEARCH_FORCE")

# Database
DATABASE_URL = os.getenv("DATABASE_URL")


APP_ENV = os.getenv("APP_ENV", "development")
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")

# Configure Logging
logging.basicConfig(
    format="%(asctime)s - %(levelname)s - %(message)s",
    level=getattr(logging, LOG_LEVEL.upper(), logging.INFO)
)

logger = logging.getLogger(__name__)
logger.setLevel(
    getattr(logging, LOG_LEVEL.upper(), logging.INFO)
)