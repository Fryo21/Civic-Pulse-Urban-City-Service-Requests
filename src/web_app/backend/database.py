import logging
from contextlib import contextmanager
import os

from config import get_settings
from mssql_python import connect, pooling

pooling(enabled=False)

logger = logging.getLogger(__name__)


class DatabaseUnavailable(RuntimeError):
    """The reporting database could not be reached or queried."""


@contextmanager
def get_connection():
    """Open one SQL connection for a read-only API operation and always close it."""
    connection = None
    try:

        settings = get_settings()
        credentials = {}

        if settings.db_authentication in {
            "SqlPassword",
            "ActiveDirectoryServicePrincipal",
        }:
            credentials = {
                "uid": settings.db_user,
                "pwd": settings.db_password,
            }

        connection = connect(
            settings.connection_string,
            timeout=settings.db_login_timeout,
            autocommit=True,
            **credentials,
        )
        connection.timeout = settings.db_query_timeout
    except Exception as error:
        if connection is not None:
            try:
                connection.close()
            except Exception:
                logger.warning("Could not close a partially opened connection.")
       
        message = str(error)

        # Redact the configured client secret before logging.
        secret = os.getenv("DB_PASSWORD")
        if secret:
            message = message.replace(secret, "[REDACTED]")

        logger.warning(
            "Azure SQL connection failed [%s]: %s",
            type(error).__name__,
            message,
        )
        raise DatabaseUnavailable("Reporting database is unavailable.") from error

    try:
        yield connection
    finally:
        try:
            connection.close()
        except Exception:
            logger.warning("Azure SQL connection cleanup failed.")
