import os


class Settings:
    DATABASE_URL: str = os.getenv("PARKING_DATABASE_URL", "sqlite:///./parking.db")
    JWT_SECRET: str = os.getenv("PARKING_JWT_SECRET", "dev-secret-change-me")
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRE_MINUTES: int = int(os.getenv("PARKING_JWT_EXPIRE_MINUTES", str(60 * 24 * 7)))

    # Reservation rules
    GRACE_MINUTES: int = int(os.getenv("PARKING_GRACE_MINUTES", "15"))  # no-show expiry after start
    EARLY_CHECKIN_MINUTES: int = int(os.getenv("PARKING_EARLY_CHECKIN_MINUTES", "15"))
    MAX_RESERVATION_HOURS: int = int(os.getenv("PARKING_MAX_RESERVATION_HOURS", "24"))
    WALK_IN_HOURS: int = int(os.getenv("PARKING_WALK_IN_HOURS", "2"))

    # Pricing
    FREE_MINUTES: int = int(os.getenv("PARKING_FREE_MINUTES", "10"))
    OVERSTAY_MULTIPLIER: float = float(os.getenv("PARKING_OVERSTAY_MULTIPLIER", "1.5"))

    CORS_ORIGINS: list[str] = os.getenv("PARKING_CORS_ORIGINS", "*").split(",")


settings = Settings()
