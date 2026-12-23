"""Authentication and Farmer Farms CRUD routes."""
from decimal import Decimal
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.auth import (
    check_login_rate_limit,
    create_access_token,
    get_current_user,
    hash_password,
    verify_password,
)
from app.database import get_db
from app.models import AuditLog, Consent, Farm, User
from app.otp_service import create_otp_challenge, verify_otp_challenge
from app.schemas import AdminOtpVerifyRequest, FarmCreate, FarmOut, LoginRequest, ProfileUpdateRequest, RegisterRequest, TokenResponse, UserOut

router = APIRouter(tags=["auth-and-farms"])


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

    # Admin-only Email OTP challenge
    if user.role == "admin":
        ch = create_otp_challenge(user.id, user.name)
        db.add(AuditLog(user_id=user.id, action="admin_otp_requested", details_json={"sent": ch["sent"]}))
        db.commit()
        return TokenResponse(
            otp_required=True,
            challenge_id=ch["challenge_id"],
            masked_email=ch["masked_email"],
            message=(
                f"6-digit OTP sent to {ch['masked_email']}."
                if ch["sent"]
                else f"SMTP not configured on server ({ch['info']}). Use test OTP: {ch['otp_for_test']}"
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
    if not user or user.role != "admin" or not user.is_active:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Admin account unavailable.")
    db.add(AuditLog(user_id=user.id, action="admin_otp_verified", details_json={"role": "admin"}))
    db.commit()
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
