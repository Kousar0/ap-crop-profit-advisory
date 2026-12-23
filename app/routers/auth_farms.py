"""Authentication and Farmer Farms CRUD routes."""
from decimal import Decimal
from pathlib import Path
import re
import uuid
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from sqlalchemy.orm import Session
from app.auth import (
    check_login_rate_limit,
    create_access_token,
    get_current_user,
    hash_password,
    verify_password,
)
from app.database import get_db
from app.ml.disease import check_image_quality
from app.models import AuditLog, Consent, Farm, User
from app.otp_service import create_email_otp, create_otp_challenge, verify_email_otp, verify_otp_challenge
from app.schemas import AdminOtpVerifyRequest, FarmCreate, FarmOut, LoginRequest, ProfileUpdateRequest, RegisterRequest, SendEmailOtpRequest, TokenResponse, UserOut

router = APIRouter(tags=["auth-and-farms"])
SELFIE_DIR = Path("data/uploads/selfies")
SELFIE_DIR.mkdir(parents=True, exist_ok=True)


@router.post("/auth/send-email-otp")
def send_email_otp(req: SendEmailOtpRequest):
    if "@" not in req.email or "." not in req.email:
        raise HTTPException(status_code=400, detail="Enter a valid email address.")
    ch = create_email_otp(req.email, req.name, purpose=f"{req.role}_registration")
    return {
        "challenge_id": ch["challenge_id"],
        "masked_email": ch["masked_email"],
        "sent": ch["sent"],
        "message": (
            f"6-digit OTP sent to {ch['masked_email']}."
            if ch["sent"]
            else f"SMTP not configured ({ch['info']}). Test OTP: {ch['otp_for_test']}"
        ),
    }


@router.post("/auth/register-with-selfie", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
async def register_with_selfie(
    name: str = Form(...),
    phone: str = Form(...),
    password: str = Form(...),
    role: str = Form("farmer"),
    language: str = Form("en"),
    email: str = Form(""),
    otp: str = Form(""),
    challenge_id: str = Form(""),
    consent_accepted: bool = Form(True),
    selfie: UploadFile | None = File(None),
    db: Session = Depends(get_db),
):
    if not consent_accepted:
        raise HTTPException(status_code=400, detail="Consent is required to register.")
    name = name.strip()
    if len(name) < 2 or not any(c.isalpha() for c in name):
        raise HTTPException(status_code=400, detail="Name must be at least 2 characters with letters.")

    digits = re.sub(r"\D", "", phone)
    if len(digits) == 12 and digits.startswith("91"):
        digits = digits[2:]
    if not re.match(r"^[6-9]\d{9}$", digits):
        raise HTTPException(status_code=400, detail="Enter a valid 10-digit Indian mobile number starting with 6-9.")

    if len(password) < 6 or not any(c.isalpha() for c in password) or not any(c.isdigit() for c in password):
        raise HTTPException(status_code=400, detail="Password must be at least 6 chars with 1 letter and 1 number.")

    role = role.lower().strip()
    if role not in ("farmer", "agronomist", "admin"):
        raise HTTPException(status_code=400, detail="Invalid role.")

    if db.query(User).filter(User.phone == digits).first():
        raise HTTPException(status_code=409, detail="Phone number already registered.")

    clean_email = email.strip().lower() or None

    # Admin & Agronomist MUST verify Email OTP; Farmer OTP is optional
    if role in ("admin", "agronomist"):
        if not clean_email or "@" not in clean_email:
            raise HTTPException(status_code=400, detail=f"{role.title()} registration requires a valid Email.")
        if not challenge_id or not otp or not verify_email_otp(challenge_id, clean_email, otp):
            raise HTTPException(status_code=401, detail=f"Valid 6-digit Email OTP is required for {role.title()} registration.")
    elif clean_email and challenge_id and otp:
        if not verify_email_otp(challenge_id, clean_email, otp):
            raise HTTPException(status_code=401, detail="Invalid Email OTP.")

    # Farmer MUST upload a valid Selfie photo (only selfie/portrait accepted)
    selfie_saved = None
    if role == "farmer":
        if selfie is None:
            raise HTTPException(status_code=400, detail="Farmer registration requires a Selfie photo.")
        img_bytes = await selfie.read()
        ok_img, img_msg = check_image_quality(img_bytes, selfie.filename or "selfie.jpg")
        if not ok_img:
            raise HTTPException(status_code=400, detail=f"Selfie rejected: {img_msg}")
        ext = Path(selfie.filename or "selfie.jpg").suffix.lower() or ".jpg"
        fname = f"selfie_{uuid.uuid4().hex[:12]}{ext}"
        fpath = SELFIE_DIR / fname
        fpath.write_bytes(img_bytes)
        selfie_saved = str(fpath)

    user = User(
        name=name,
        phone=digits,
        email=clean_email,
        selfie_path=selfie_saved,
        password_hash=hash_password(password),
        role=role,
        language=language if language in ("en", "te", "hi", "kn") else "en",
    )
    db.add(user)
    db.flush()
    db.add(Consent(user_id=user.id, accepted=True, version="1.0"))
    db.add(AuditLog(user_id=user.id, action="user_registered", details_json={"role": role, "has_selfie": bool(selfie_saved)}))
    db.commit()
    db.refresh(user)

    token = create_access_token(user.id, user.role)
    return TokenResponse(
        access_token=token,
        user=UserOut(
            id=user.id,
            name=user.name,
            phone=user.phone,
            email=user.email,
            selfie_path=user.selfie_path,
            role=user.role,
            language=user.language,
            consent_accepted=True,
        ),
    )


@router.post("/auth/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
def register(req: RegisterRequest, db: Session = Depends(get_db)):
    if not req.consent_accepted:
        raise HTTPException(status_code=400, detail="Consent is required to register.")
    existing = db.query(User).filter(User.phone == req.phone).first()
    if existing:
        raise HTTPException(status_code=409, detail="Phone number already registered.")

    user = User(
        name=req.name.strip(),
        phone=req.phone.strip(),
        password_hash=hash_password(req.password),
        role="farmer",
        language=req.language,
    )
    db.add(user)
    db.flush()
    db.add(Consent(user_id=user.id, accepted=True, version="1.0"))
    db.add(AuditLog(user_id=user.id, action="user_registered", details_json={"role": "farmer"}))
    db.commit()
    db.refresh(user)

    token = create_access_token(user.id, user.role)
    return TokenResponse(
        access_token=token,
        user=UserOut(
            id=user.id,
            name=user.name,
            phone=user.phone,
            role=user.role,
            language=user.language,
            consent_accepted=True,
        ),
    )


@router.post("/auth/login", response_model=TokenResponse)
def login(req: LoginRequest, db: Session = Depends(get_db)):
    check_login_rate_limit(req.phone.strip())
    user = db.query(User).filter(User.phone == req.phone.strip()).first()
    if not user or not verify_password(req.password, user.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid phone or password.")

    # Admin & Agronomist Email OTP challenge on login; Farmer logs in directly
    if user.role in ("admin", "agronomist"):
        ch = create_otp_challenge(user.id, user.name, user.email)
        db.add(AuditLog(user_id=user.id, action=f"{user.role}_otp_requested", details_json={"sent": ch["sent"]}))
        db.commit()
        return TokenResponse(
            otp_required=True,
            challenge_id=ch["challenge_id"],
            masked_email=ch["masked_email"],
            message=(
                f"6-digit OTP sent to {ch['masked_email']}."
                if ch["sent"]
                else f"SMTP not configured ({ch['info']}). Test OTP: {ch['otp_for_test']}"
            ),
        )

    token = create_access_token(user.id, user.role)
    return TokenResponse(
        access_token=token,
        user=UserOut(
            id=user.id,
            name=user.name,
            phone=user.phone,
            role=user.role,
            language=user.language,
            consent_accepted=True,
        ),
    )


@router.post("/auth/admin/verify-otp", response_model=TokenResponse)
def verify_admin_otp(req: AdminOtpVerifyRequest, db: Session = Depends(get_db)):
    uid = verify_otp_challenge(req.challenge_id, req.otp)
    if not uid:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired OTP.")
    user = db.get(User, uid)
    if not user or user.role not in ("admin", "agronomist") or not user.is_active:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Account unavailable.")
    db.add(AuditLog(user_id=user.id, action=f"{user.role}_otp_verified", details_json={"role": user.role}))
    db.commit()
    token = create_access_token(user.id, user.role)
    return TokenResponse(
        access_token=token,
        user=UserOut(
            id=user.id,
            name=user.name,
            phone=user.phone,
            email=user.email,
            selfie_path=user.selfie_path,
            role=user.role,
            language=user.language,
            consent_accepted=True,
        ),
    )


@router.get("/auth/me", response_model=UserOut)
def me(current_user: User = Depends(get_current_user)):
    return UserOut(
        id=current_user.id,
        name=current_user.name,
        phone=current_user.phone,
        role=current_user.role,
        language=current_user.language,
        consent_accepted=True,
    )


@router.put("/auth/me", response_model=UserOut)
def update_profile(
    req: ProfileUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    current_user.name = req.name.strip()
    current_user.language = req.language
    db.add(AuditLog(user_id=current_user.id, action="profile_updated", details_json={"language": req.language}))
    db.commit()
    db.refresh(current_user)
    return UserOut(
        id=current_user.id,
        name=current_user.name,
        phone=current_user.phone,
        role=current_user.role,
        language=current_user.language,
        consent_accepted=True,
    )


@router.delete("/auth/me", status_code=status.HTTP_204_NO_CONTENT)
def delete_my_account(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    db.delete(current_user)
    db.commit()


@router.get("/farms", response_model=list[FarmOut])
def list_my_farms(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return db.query(Farm).filter(Farm.farmer_id == current_user.id).order_by(Farm.id.desc()).all()


@router.post("/farms", response_model=FarmOut, status_code=status.HTTP_201_CREATED)
def create_farm(req: FarmCreate, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    farm = Farm(
        farmer_id=current_user.id,
        name=req.name.strip(),
        state="Karnataka",
        district=req.district.strip(),
        latitude=Decimal(str(req.latitude)) if req.latitude is not None else None,
        longitude=Decimal(str(req.longitude)) if req.longitude is not None else None,
        acres=Decimal(str(req.acres)),
        soil_ph=Decimal(str(req.soil_ph)),
        water_source=req.water_source,
        season=req.season,
    )
    db.add(farm)
    db.commit()
    db.refresh(farm)
    return farm


@router.get("/farms/{farm_id}", response_model=FarmOut)
def get_farm(farm_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    farm = db.get(Farm, farm_id)
    if not farm or farm.farmer_id != current_user.id:
        raise HTTPException(status_code=404, detail="Farm not found.")
    return farm


@router.delete("/farms/{farm_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_farm(farm_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    farm = db.get(Farm, farm_id)
    if not farm or farm.farmer_id != current_user.id:
        raise HTTPException(status_code=404, detail="Farm not found.")
    db.delete(farm)
    db.commit()
