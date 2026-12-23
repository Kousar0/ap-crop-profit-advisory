"""Seed database with demo users, AP crops, practice data, and approved advisory notes."""
from datetime import date
from decimal import Decimal
from sqlalchemy.orm import Session
from app.auth import hash_password
from app.config import get_settings
from app.ml.data_gen import CROP_PROFILES, generate_practice_datasets
from app.ml.train import train_models
from app.models import (
    AdvisoryNote,
    Consent,
    Crop,
    CultivationCost,
    Farm,
    MarketPrice,
    ModelVersion,
    User,
    YieldHistory,
)

settings = get_settings()

SEED_NOTES = [
    {
        "crop": "paddy",
        "topic": "Fertilizer & Water Care",
        "language": "en",
        "content": "For Paddy in Andhra Pradesh: Apply 25 kg DAP + 20 kg MOP/acre at transplanting, and top-dress Urea at 20-25 days and 45-50 days. Keep 2-3 cm water during vegetative growth.",
        "source_name": "ANGRAU AP Package of Practices (Practice Note)",
        "source_page": "p. 12",
        "approved": True,
    },
    {
        "crop": "paddy",
        "topic": "ఎరువులు మరియు నీటి యాజమాన్యం",
        "language": "te",
        "content": "వరి పంటకు నాట్లు వేసేటప్పుడు ఎకరాకు 25 కిలోల DAP + 20 కిలోల MOP వేయండి. 20-25 రోజులకు మరియు 45 రోజులకు యూరియా పైపాటుగా వేయండి.",
        "source_name": "ANGRAU AP Package of Practices (Practice Note)",
        "source_page": "p. 12",
        "approved": True,
    },
    {
        "crop": "cotton",
        "topic": "Cotton Fertilizer & Bollworm Care",
        "language": "en",
        "content": "For Cotton: Apply 25 kg DAP + 15 kg MOP/acre at sowing. Install pheromone traps (4/acre) for Pink Bollworm and yellow sticky traps for Whitefly.",
        "source_name": "ANGRAU Cotton Advisory (Practice Note)",
        "source_page": "p. 18",
        "approved": True,
    },
    {
        "crop": "chilli",
        "topic": "Guntur Chilli Care",
        "language": "en",
        "content": "For Chilli: Use raised beds or drip irrigation to prevent wilt. Apply 35 kg DAP + 25 kg MOP + FYM at transplanting and monitor for Thrips/Mites.",
        "source_name": "Dr. YSR Horticultural University Guide (Practice Note)",
        "source_page": "p. 27",
        "approved": True,
    },
    {
        "crop": "groundnut",
        "topic": "Gypsum Application",
        "language": "en",
        "content": "Apply 200 kg/acre Gypsum at flowering (30-35 DAS) for Groundnut in Rayalaseema sandy loam soils for healthy pod filling.",
        "source_name": "ANGRAU Groundnut Guide (Practice Note)",
        "source_page": "p. 31",
        "approved": True,
    },
    {
        "crop": "maize",
        "topic": "Fall Armyworm & Irrigation",
        "language": "en",
        "content": "Monitor Maize at knee-high stage for Fall Armyworm whorl damage. Irrigate at knee-high, tasseling, and grain-filling stages.",
        "source_name": "ANGRAU Maize Advisory (Practice Note)",
        "source_page": "p. 22",
        "approved": True,
    },
]


def seed_database(db: Session) -> None:
    demo_users = [
        ("Ramesh Babu (Farmer)", settings.DEMO_FARMER_PHONE, settings.DEMO_FARMER_PASSWORD, "farmer", "en"),
        ("Dr. Lakshmi Devi (Agronomist)", settings.DEMO_AGRONOMIST_PHONE, settings.DEMO_AGRONOMIST_PASSWORD, "agronomist", "en"),
        ("System Admin", settings.DEMO_ADMIN_PHONE, settings.DEMO_ADMIN_PASSWORD, "admin", "en"),
    ]
    for name, phone, pwd, role, lang in demo_users:
        user = db.query(User).filter(User.phone == phone).first()
        if not user:
            user = User(
                name=name,
                phone=phone,
                password_hash=hash_password(pwd),
                role=role,
                language=lang,
            )
            db.add(user)
            db.flush()
            db.add(Consent(user_id=user.id, accepted=True, version="1.0"))

            if role == "farmer":
                db.add(Farm(
                    farmer_id=user.id,
                    name="Guntur Delta Plot",
                    state="Andhra Pradesh",
                    district="Guntur",
                    latitude=Decimal("16.3067"),
                    longitude=Decimal("80.4365"),
                    acres=Decimal("3.50"),
                    soil_ph=Decimal("6.60"),
                    water_source="canal",
                    season="kharif",
                ))

    for code, prof in CROP_PROFILES.items():
        if not db.query(Crop).filter(Crop.code == code).first():
            db.add(Crop(
                code=code,
                name_en=prof["name_en"],
                name_hi=prof["name_hi"],
                name_kn=prof.get("name_te", prof["name_kn"]),
                ph_min=Decimal(str(prof["ph_min"])),
                ph_max=Decimal(str(prof["ph_max"])),
                rain_min_mm=prof["rain_min_mm"],
                rain_max_mm=prof["rain_max_mm"],
                water_need=prof["water_need"],
                source_note="Practice data (AP sample crop rules)",
            ))

    if db.query(AdvisoryNote).count() == 0:
        for n in SEED_NOTES:
            db.add(AdvisoryNote(**n))

    if db.query(YieldHistory).count() == 0:
        df_y, df_p, df_c = generate_practice_datasets("data")
        for r in df_y.head(200).itertuples():
            db.add(YieldHistory(
                crop=r.crop,
                district=r.district,
                season=r.season,
                year=int(r.year),
                rain_mm=Decimal(str(r.rain_mm)),
                yield_q_per_acre=Decimal(str(r.yield_q_per_acre)),
                source=r.source,
                is_practice=True,
            ))
        for r in df_p.head(150).itertuples():
            db.add(MarketPrice(
                crop=r.crop,
                district=r.district,
                market=r.market,
                variety=r.variety,
                price_date=date.fromisoformat(str(r.price_date)),
                min_price=Decimal(str(r.min_price)),
                modal_price=Decimal(str(r.modal_price)),
                max_price=Decimal(str(r.max_price)),
                source=r.source,
                is_practice=True,
            ))
        for r in df_c.itertuples():
            db.add(CultivationCost(
                crop=r.crop,
                state=r.state,
                year=int(r.year),
                cost_per_acre=Decimal(str(r.cost_per_acre)),
                source=r.source,
                is_practice=True,
            ))

    if db.query(ModelVersion).count() == 0:
        bundle = train_models("data")
        m = bundle["metrics"]
        db.add(ModelVersion(
            version_tag=bundle["version_tag"],
            model_type=bundle["model_type"],
            mae=Decimal(str(m["selected_mae"])),
            rmse=Decimal(str(m["selected_rmse"])),
            baseline_mae=Decimal(str(m["baseline_mae"])),
            is_active=True,
            is_practice=True,
        ))

    db.commit()
