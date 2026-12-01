import math
from urllib.parse import urlsplit

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    rabbitmq_url: str = Field(min_length=1)
    hdfs_web_url: str = Field(min_length=1)
    hdfs_timeout_seconds: float = Field(gt=0)

    model_config = SettingsConfigDict(
        env_file=".env",
        extra="ignore",
    )

    @field_validator("rabbitmq_url")
    @classmethod
    def validate_rabbitmq_url(cls, value: str) -> str:
        parsed = urlsplit(value)
        if (
            parsed.scheme not in {"amqp", "amqps"}
            or not parsed.hostname
            or not parsed.username
            or not parsed.password
            or not parsed.path.strip("/")
        ):
            raise ValueError(
                "rabbitmq_url must be an authenticated AMQP URL with a virtual host"
            )
        try:
            _ = parsed.port
        except ValueError as error:
            raise ValueError("rabbitmq_url must contain a valid port") from error
        return value

    @field_validator("hdfs_web_url")
    @classmethod
    def validate_hdfs_web_url(cls, value: str) -> str:
        parsed = urlsplit(value)
        if (
            parsed.scheme not in {"http", "https"}
            or not parsed.hostname
            or parsed.path not in {"", "/"}
            or parsed.query
            or parsed.fragment
        ):
            raise ValueError(
                "hdfs_web_url must be an HTTP(S) base URL without an API path"
            )
        try:
            _ = parsed.port
        except ValueError as error:
            raise ValueError("hdfs_web_url must contain a valid port") from error
        return value.rstrip("/")

    @field_validator("hdfs_timeout_seconds")
    @classmethod
    def validate_hdfs_timeout_seconds(cls, value: float) -> float:
        if not math.isfinite(value):
            raise ValueError("hdfs_timeout_seconds must be finite")
        return value


def load_settings() -> Settings:
    return Settings()