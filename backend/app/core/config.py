from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    """
    Central application configuration.

    Settings are loaded from environment variables
    and the root .env file.
    """

    # Application information
    app_name: str = "FadesOnWheelz API"
    app_version: str = "1.0.0"
    app_description: str = "Mobile barber booking and business management API"

    # Database configuration
    database_url: str

    # Pydantic Settings configuration
    model_config = SettingsConfigDict(
        env_file="../.env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore"
    )


settings = Settings()
