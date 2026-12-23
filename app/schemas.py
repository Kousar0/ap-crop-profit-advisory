"""Pydantic schemas for requests and responses."""
from datetime import datetime, date
import re
from pydantic import BaseModel, Field, field_validator


class RegisterRequest(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    phone: str = Field(min_length=10, max_length=15)
    password: str = Field(min_length=6, max_length=100)
    language: str = Field(default="en", pattern="^(en|te|hi|kn)$")
    consent_accepted: bool = True

    @field_validator("name")
    @classmethod
    def validate_name(cls, v: str) -> str:
        v = v.strip()
        if len(v) < 2 or not any(c.isalpha() for c in v):
            raise ValueError("Name must be at least 2 characters and contain letters.")
        return v

    @field_validator("phone")
    @classmethod
    def validate_phone(cls, v: str) -> str:
        digits = re.sub(r"\D", "", v)
        if len(digits) == 12 and digits.startswith("91"):
            digits = digits[2:]
        if not re.match(r"^[6-9]\d{9}$", digits):
            raise ValueError("Enter a valid 10-digit Indian mobile number starting with 6-9.")
        return digits

    @field_validator("password")
    @classmethod
    def validate_password(cls, v: str) -> str:
        if not any(c.isalpha() for c in v) or not any(c.isdigit() for c in v):
            raise ValueError("Password must include at least 1 letter and 1 number.")
        return v


class LoginRequest(BaseModel):
    phone: str = Field(min_length=6, max_length=20)
    password: str = Field(min_length=1, max_length=100)


class UserOut(BaseModel):
    id: int
    name: str
    phone: str
    email: str | None = None
    selfie_path: str | None = None
    role: str
    language: str
    consent_accepted: bool = True

    model_config = {"from_attributes": True}


class TokenResponse(BaseModel):
    access_token: str | None = None
    token_type: str = "bearer"
    user: UserOut | None = None
    otp_required: bool = False
    challenge_id: str | None = None
    masked_email: str | None = None
    message: str | None = None


class AdminOtpVerifyRequest(BaseModel):
    challenge_id: str = Field(min_length=8, max_length=120)
    otp: str = Field(min_length=6, max_length=6, pattern=r"^\d{6}$")


class FarmCreate(BaseModel):
    name: str = Field(default="My Farm", min_length=1, max_length=120)
    district: str = Field(min_length=2, max_length=80)
    latitude: float | None = Field(default=None, ge=11.0, le=19.0)
    longitude: float | None = Field(default=None, ge=74.0, le=79.0)
    acres: float = Field(gt=0, le=1000)
    soil_ph: float = Field(ge=4.0, le=9.5)
    water_source: str = Field(default="rainfed", pattern="^(rainfed|borewell|canal|drip)$")
    season: str = Field(default="kharif", pattern="^(kharif|rabi|summer)$")


class FarmOut(BaseModel):
    id: int
    farmer_id: int
    name: str
    state: str
    district: str
    latitude: float | None
    longitude: float | None
    acres: float
    soil_ph: float
    water_source: str
    season: str

    model_config = {"from_attributes": True}


class RecommendRequest(BaseModel):
    farm_id: int | None = None
    district: str = Field(default="Guntur", min_length=2, max_length=80)
    acres: float = Field(default=2.0, gt=0, le=1000)
    soil_ph: float = Field(default=6.5, ge=4.0, le=9.5)
    rain_mm: float = Field(default=850.0, ge=200, le=2000)
    water_source: str = Field(default="rainfed", pattern="^(rainfed|borewell|canal|drip)$")
    season: str = Field(default="kharif", pattern="^(kharif|rabi|summer)$")


class WhatIfRequest(RecommendRequest):
    rain_delta_pct: float = Field(default=0.0, ge=-50.0, le=50.0)
    price_delta_pct: float = Field(default=0.0, ge=-50.0, le=50.0)
    cost_delta_pct: float = Field(default=0.0, ge=-50.0, le=50.0)


class CropResult(BaseModel):
    crop: str
    yield_q_per_acre: float
    price_median: float
    price_low: float
    price_high: float
    cost_per_acre: float
    expected_profit: float
    worst_profit: float
    best_profit: float
    roi_pct: float = 0.0
    breakeven_price: float = 0.0
    price_forecast_30d: float = 0.0
    water_need: str = "medium"
    risk_level: str
    loss_probability_pct: float
    reasons: list[str]
    model_predictions: dict[str, float] = {}
    fertilizer_plan: list[str] = []
    care_steps: list[str] = []
    data_source: str
    data_date: str
    is_practice: bool


class ExcludedCrop(BaseModel):
    crop: str
    reason: str


class RecommendResponse(BaseModel):
    prediction_id: int | None = None
    district: str
    season: str
    acres: float
    is_practice: bool
    model_version: str
    model_metrics: dict = {}
    data_date: str
    ranked_crops: list[CropResult]
    excluded_crops: list[ExcludedCrop]


class FeedbackCreate(BaseModel):
    prediction_id: int
    rating: int = Field(ge=1, le=5)
    actual_yield_q: float | None = Field(default=None, ge=0)
    comment: str | None = Field(default=None, max_length=1000)


class AskRequest(BaseModel):
    question: str = Field(min_length=3, max_length=1000)
    language: str = Field(default="en", pattern="^(en|te|hi|kn)$")
    crop: str | None = None


class NoteCreate(BaseModel):
    crop: str = Field(min_length=2, max_length=40)
    topic: str = Field(min_length=2, max_length=120)
    language: str = Field(default="en", pattern="^(en|te|hi|kn)$")
    content: str = Field(min_length=5)
    source_name: str = Field(min_length=2, max_length=180)
    source_page: str | None = None
    approved: bool = False


class ExpertReplyRequest(BaseModel):
    diagnosis: str | None = None
    reply: str = Field(min_length=2, max_length=2000)


class ProfileUpdateRequest(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    language: str = Field(default="en", pattern="^(en|te|hi|kn)$")


class RoleUpdateRequest(BaseModel):
    role: str = Field(pattern="^(farmer|agronomist|admin)$")
    is_active: bool = True


class SendEmailOtpRequest(BaseModel):
    email: str = Field(min_length=5, max_length=160)
    role: str = Field(default="admin", pattern="^(farmer|agronomist|admin)$")
    name: str = Field(default="User", min_length=2, max_length=120)


class EmailPdfRequest(BaseModel):
    email: str = Field(min_length=5, max_length=160)
    district: str = "Guntur"
    acres: float = 2.0
    soil_ph: float = 6.5
    rain_mm: float = 850.0
    water_source: str = "canal"
    season: str = "kharif"


class FertilizerCalcRequest(BaseModel):
    crop: str = "paddy"
    acres: float = Field(gt=0, le=1000)
    soil_ph: float = Field(default=6.5, ge=4.0, le=9.5)


class BroadcastAlertRequest(BaseModel):
    title: str = Field(min_length=3, max_length=160)
    message: str = Field(min_length=5, max_length=1000)
    kind: str = Field(default="alert", pattern="^(alert|info|price_spike|weather)$")
