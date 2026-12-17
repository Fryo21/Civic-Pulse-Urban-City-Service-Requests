import os
import re
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

from dotenv import load_dotenv

# Load only the web application's configuration, not the ingestion configuration.
load_dotenv(Path(__file__).resolve().parent / ".env", interpolate=False)


def _positive_int(name: str, default: int, maximum: int) -> int:
    value = int(os.getenv(name, str(default)))
    if not 1 <= value <= maximum:
        raise ValueError(f"{name} must be between 1 and {maximum}.")
    return value


@dataclass(frozen=True)
class Settings:
    db_host: str
    db_name: str
    db_port: int
    db_authentication: str
    db_login_timeout: int
    db_query_timeout: int
    cors_origins: tuple[str, ...]
    db_user: str = ""
    db_password: str = field(default="", repr=False)

    @property
    def connection_string(self) -> str:
        # Component validation prevents accidental connection-string injection.
        if not re.fullmatch(r"[A-Za-z0-9.-]+", self.db_host):
            raise ValueError("DB_HOST must be a server hostname.")
        if not re.fullmatch(r"[A-Za-z0-9_.-]+", self.db_name):
            raise ValueError("DB_NAME must be a database name.")
        if self.db_authentication not in {
            "SqlPassword",
            "ActiveDirectoryDefault",
            "ActiveDirectoryMSI",
            "ActiveDirectoryServicePrincipal",
        }:
            raise ValueError("Unsupported DB_AUTHENTICATION method.")

        if self.db_authentication in {
            "SqlPassword",
            "ActiveDirectoryServicePrincipal",
        } and (not self.db_user or not self.db_password):
            raise ValueError("DB_USER and DB_PASSWORD must be configured.")

        # SQL authentication uses UID/PWD passed separately to the driver.
        auth = "" if self.db_authentication == "SqlPassword" else f"Authentication={self.db_authentication};"

        return (
            f"Server={self.db_host},{self.db_port};"
            f"Database={self.db_name};"
            f"{auth}"
            "Encrypt=yes;"
            "TrustServerCertificate=no;"
        )


@lru_cache
def get_settings() -> Settings:
    origins = tuple(
        value.strip().rstrip("/")
        for value in os.getenv(
            "CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173"
        ).split(",")
        if value.strip()
    )
    if not origins or any(origin == "*" for origin in origins):
        raise ValueError("CORS_ORIGINS must contain explicit frontend origins.")
    return Settings(
        db_host=os.getenv("DB_HOST", "").strip(),
        db_name=os.getenv("DB_NAME", "").strip(),
        db_port=_positive_int("DB_PORT", 1433, 65535),
        db_authentication=os.getenv("DB_AUTHENTICATION", "SqlPassword").strip(),
        db_login_timeout=_positive_int("DB_LOGIN_TIMEOUT", 60, 300),
        db_query_timeout=_positive_int("DB_QUERY_TIMEOUT", 30, 300),
        cors_origins=origins,
        db_user=os.getenv("DB_USER", "").strip(),
        db_password=os.getenv("DB_PASSWORD", ""),
    )
