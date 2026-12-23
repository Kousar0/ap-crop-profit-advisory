"""SQLAlchemy 2.0 ORM models for MySQL 8.x (InnoDB, utf8mb4, DECIMAL money)."""
from datetime import datetime, date
from decimal import Decimal
from sqlalchemy import (
    BigInteger,
    Boolean,
    Date,
    DateTime,
    Enum,
    ForeignKey,
    Index,
    Integer,
    JSON,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.database import Base

PKBigInt = BigInteger().with_variant(Integer, "sqlite")


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(PKBigInt, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    phone: Mapped[str] = mapped_column(String(20), unique=True, nullable=False, index=True)
    email: Mapped[str | None] = mapped_column(String(160), nullable=True, index=True)
    selfie_path: Mapped[str | None] = mapped_column(String(255), nullable=True)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[str] = mapped_column(
        Enum("farmer", "agronomist", "admin", name="user_role"),
        nullable=False,
        default="farmer",
        index=True,
    )
    language: Mapped[str] = mapped_column(String(8), nullable=False, default="en")
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    consents: Mapped[list["Consent"]] = relationship(back_populates="user", cascade="all, delete-orphan")
    farms: Mapped[list["Farm"]] = relationship(back_populates="farmer", cascade="all, delete-orphan")
    notifications: Mapped[list["Notification"]] = relationship(back_populates="user", cascade="all, delete-orphan")


class Consent(Base):
    __tablename__ = "consents"

    id: Mapped[int] = mapped_column(PKBigInt, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    accepted: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    version: Mapped[str] = mapped_column(String(20), nullable=False, default="1.0")
    accepted_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    user: Mapped["User"] = relationship(back_populates="consents")


class Farm(Base):
    __tablename__ = "farms"

    id: Mapped[int] = mapped_column(PKBigInt, primary_key=True, autoincrement=True)
    farmer_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False, default="My Farm")
    state: Mapped[str] = mapped_column(String(60), nullable=False, default="Karnataka")
    district: Mapped[str] = mapped_column(String(80), nullable=False, index=True)
    latitude: Mapped[Decimal | None] = mapped_column(Numeric(9, 6), nullable=True)
    longitude: Mapped[Decimal | None] = mapped_column(Numeric(9, 6), nullable=True)
    acres: Mapped[Decimal] = mapped_column(Numeric(8, 2), nullable=False)
    soil_ph: Mapped[Decimal] = mapped_column(Numeric(4, 2), nullable=False)
    water_source: Mapped[str] = mapped_column(
        Enum("rainfed", "borewell", "canal", "drip", name="water_source_enum"),
        nullable=False,
        default="rainfed",
    )
    season: Mapped[str] = mapped_column(
        Enum("kharif", "rabi", "summer", name="season_enum"),
        nullable=False,
        default="kharif",
    )
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    farmer: Mapped["User"] = relationship(back_populates="farms")
    predictions: Mapped[list["Prediction"]] = relationship(back_populates="farm", cascade="all, delete-orphan")


class Crop(Base):
    __tablename__ = "crops"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    code: Mapped[str] = mapped_column(String(40), unique=True, nullable=False)
    name_en: Mapped[str] = mapped_column(String(80), nullable=False)
    name_hi: Mapped[str] = mapped_column(String(80), nullable=False)
    name_kn: Mapped[str] = mapped_column(String(80), nullable=False)
    ph_min: Mapped[Decimal] = mapped_column(Numeric(4, 2), nullable=False)
    ph_max: Mapped[Decimal] = mapped_column(Numeric(4, 2), nullable=False)
    rain_min_mm: Mapped[int] = mapped_column(Integer, nullable=False)
    rain_max_mm: Mapped[int] = mapped_column(Integer, nullable=False)
    water_need: Mapped[str] = mapped_column(String(20), nullable=False, default="medium")
    source_note: Mapped[str] = mapped_column(String(255), nullable=False, default="Practice data")


class MarketPrice(Base):
    __tablename__ = "market_prices"
    __table_args__ = (
        UniqueConstraint("crop", "market", "variety", "price_date", name="uq_market_price"),
        Index("ix_market_prices_crop_date", "crop", "price_date"),
    )

    id: Mapped[int] = mapped_column(PKBigInt, primary_key=True, autoincrement=True)
    crop: Mapped[str] = mapped_column(String(40), nullable=False, index=True)
    district: Mapped[str] = mapped_column(String(80), nullable=False, index=True)
    market: Mapped[str] = mapped_column(String(100), nullable=False)
    variety: Mapped[str] = mapped_column(String(80), nullable=False, default="FAQ")
    price_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    min_price: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    modal_price: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    max_price: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    source: Mapped[str] = mapped_column(String(120), nullable=False, default="Synthetic Practice")
    is_practice: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)


class YieldHistory(Base):
    __tablename__ = "yield_history"
    __table_args__ = (
        UniqueConstraint("crop", "district", "season", "year", name="uq_yield_history"),
    )

    id: Mapped[int] = mapped_column(PKBigInt, primary_key=True, autoincrement=True)
    crop: Mapped[str] = mapped_column(String(40), nullable=False, index=True)
    district: Mapped[str] = mapped_column(String(80), nullable=False, index=True)
    season: Mapped[str] = mapped_column(String(20), nullable=False, default="kharif")
    year: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    rain_mm: Mapped[Decimal] = mapped_column(Numeric(8, 2), nullable=False)
    yield_q_per_acre: Mapped[Decimal] = mapped_column(Numeric(8, 2), nullable=False)
    source: Mapped[str] = mapped_column(String(120), nullable=False, default="Synthetic Practice")
    is_practice: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)


class CultivationCost(Base):
    __tablename__ = "cultivation_costs"
    __table_args__ = (
        UniqueConstraint("crop", "state", "year", name="uq_cultivation_cost"),
    )

    id: Mapped[int] = mapped_column(PKBigInt, primary_key=True, autoincrement=True)
    crop: Mapped[str] = mapped_column(String(40), nullable=False, index=True)
    state: Mapped[str] = mapped_column(String(60), nullable=False, default="Karnataka")
    year: Mapped[int] = mapped_column(Integer, nullable=False)
    cost_per_acre: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    source: Mapped[str] = mapped_column(String(255), nullable=False, default="Synthetic Practice")
    is_practice: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)


class WeatherCache(Base):
    __tablename__ = "weather_cache"
    __table_args__ = (
        UniqueConstraint("district", "forecast_date", name="uq_weather_district_date"),
    )

    id: Mapped[int] = mapped_column(PKBigInt, primary_key=True, autoincrement=True)
    district: Mapped[str] = mapped_column(String(80), nullable=False, index=True)
    forecast_date: Mapped[date] = mapped_column(Date, nullable=False)
    temp_c: Mapped[Decimal] = mapped_column(Numeric(5, 2), nullable=False)
    rain_mm: Mapped[Decimal] = mapped_column(Numeric(7, 2), nullable=False)
    humidity_pct: Mapped[int] = mapped_column(Integer, nullable=False, default=60)
    wind_kmh: Mapped[Decimal] = mapped_column(Numeric(6, 2), nullable=False, default=Decimal("10.0"))
    payload_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    fetched_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())


class Prediction(Base):
    __tablename__ = "predictions"

    id: Mapped[int] = mapped_column(PKBigInt, primary_key=True, autoincrement=True)
    farm_id: Mapped[int | None] = mapped_column(BigInteger, ForeignKey("farms.id", ondelete="SET NULL"), nullable=True, index=True)
    user_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    district: Mapped[str] = mapped_column(String(80), nullable=False)
    top_crop: Mapped[str] = mapped_column(String(40), nullable=False)
    expected_profit: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    worst_profit: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    best_profit: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    risk_level: Mapped[str] = mapped_column(String(16), nullable=False)
    inputs_json: Mapped[dict] = mapped_column(JSON, nullable=False)
    results_json: Mapped[dict] = mapped_column(JSON, nullable=False)
    model_version: Mapped[str] = mapped_column(String(60), nullable=False)
    data_date: Mapped[date] = mapped_column(Date, nullable=False)
    is_practice: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    farm: Mapped["Farm | None"] = relationship(back_populates="predictions")
    feedbacks: Mapped[list["Feedback"]] = relationship(back_populates="prediction", cascade="all, delete-orphan")


class DiseaseCase(Base):
    __tablename__ = "disease_cases"

    id: Mapped[int] = mapped_column(PKBigInt, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    crop: Mapped[str] = mapped_column(String(40), nullable=False, index=True)
    image_path: Mapped[str] = mapped_column(String(255), nullable=False)
    predicted_label: Mapped[str] = mapped_column(String(100), nullable=False)
    confidence: Mapped[Decimal] = mapped_column(Numeric(5, 4), nullable=False)
    status: Mapped[str] = mapped_column(
        Enum("auto_resolved", "pending_expert", "expert_replied", name="disease_status_enum"),
        nullable=False,
        default="pending_expert",
        index=True,
    )
    quality_ok: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    quality_notes: Mapped[str | None] = mapped_column(String(255), nullable=True)
    expert_id: Mapped[int | None] = mapped_column(BigInteger, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    expert_diagnosis: Mapped[str | None] = mapped_column(String(120), nullable=True)
    expert_reply: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    replied_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)


class AdvisoryNote(Base):
    __tablename__ = "advisory_notes"

    id: Mapped[int] = mapped_column(PKBigInt, primary_key=True, autoincrement=True)
    crop: Mapped[str] = mapped_column(String(40), nullable=False, index=True)
    topic: Mapped[str] = mapped_column(String(120), nullable=False)
    language: Mapped[str] = mapped_column(String(8), nullable=False, default="en", index=True)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    source_name: Mapped[str] = mapped_column(String(180), nullable=False)
    source_page: Mapped[str | None] = mapped_column(String(40), nullable=True)
    approved: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, index=True)
    approved_by: Mapped[int | None] = mapped_column(BigInteger, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())


class Question(Base):
    __tablename__ = "questions"

    id: Mapped[int] = mapped_column(PKBigInt, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    language: Mapped[str] = mapped_column(String(8), nullable=False, default="en")
    question_text: Mapped[str] = mapped_column(Text, nullable=False)
    answer_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    source_citation: Mapped[str | None] = mapped_column(String(255), nullable=True)
    escalated: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, index=True)
    expert_reply: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())


class Feedback(Base):
    __tablename__ = "feedback"

    id: Mapped[int] = mapped_column(PKBigInt, primary_key=True, autoincrement=True)
    prediction_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("predictions.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    rating: Mapped[int] = mapped_column(Integer, nullable=False)
    actual_yield_q: Mapped[Decimal | None] = mapped_column(Numeric(8, 2), nullable=True)
    comment: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    prediction: Mapped["Prediction"] = relationship(back_populates="feedbacks")


class Notification(Base):
    __tablename__ = "notifications"

    id: Mapped[int] = mapped_column(PKBigInt, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    kind: Mapped[str] = mapped_column(String(40), nullable=False, default="info")
    title: Mapped[str] = mapped_column(String(160), nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    is_read: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    user: Mapped["User"] = relationship(back_populates="notifications")


class ModelVersion(Base):
    __tablename__ = "model_versions"

    id: Mapped[int] = mapped_column(PKBigInt, primary_key=True, autoincrement=True)
    version_tag: Mapped[str] = mapped_column(String(60), unique=True, nullable=False)
    model_type: Mapped[str] = mapped_column(String(60), nullable=False)
    mae: Mapped[Decimal] = mapped_column(Numeric(8, 4), nullable=False)
    rmse: Mapped[Decimal] = mapped_column(Numeric(8, 4), nullable=False)
    baseline_mae: Mapped[Decimal] = mapped_column(Numeric(8, 4), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, index=True)
    is_practice: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())


class AuditLog(Base):
    __tablename__ = "audit_log"

    id: Mapped[int] = mapped_column(PKBigInt, primary_key=True, autoincrement=True)
    user_id: Mapped[int | None] = mapped_column(BigInteger, ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    action: Mapped[str] = mapped_column(String(80), nullable=False, index=True)
    details_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
