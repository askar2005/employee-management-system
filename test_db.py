
from sqlalchemy import create_engine, text
from sqlalchemy.exc import SQLAlchemyError
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    DATABASE_URL: str

    model_config = SettingsConfigDict(
        env_file=".env",
        extra="ignore"
    )


try:
    settings = Settings()

    engine = create_engine(settings.DATABASE_URL)

    with engine.connect() as connection:
        result = connection.execute(
            text("SELECT current_database(), current_user, version()")
        )

        database, user, version = result.fetchone()

        print("DATABASE CONNECTION SUCCESSFUL!")
        print("Database:", database)
        print("User:", user)
        print("PostgreSQL:", version)

except SQLAlchemyError as error:
    print("DATABASE CONNECTION FAILED!")
    print("Error:", error)

except Exception as error:
    print("CONFIGURATION ERROR!")
    print("Error:", error)
