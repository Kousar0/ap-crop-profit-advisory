"""Crop recommendation, What-If simulation, leaf disease screening, Q&A, and feedback routes."""
from datetime import date, datetime, timezone
from decimal import Decimal
from pathlib import Path
import uuid
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from fastapi.responses import Response
from sqlalchemy import or_
from sqlalchemy.orm import Session
from app.auth import get_current_user
from app.database import get_db
from app.ml.disease import CONFIDENCE_THRESHOLD, check_image_quality, screen_leaf_image
from app.ml.engine import recommend_crops
from app.models import AdvisoryNote, DiseaseCase, Feedback, Prediction, Question, User
from app.pdf_service import generate_advisory_pdf, send_pdf_report_email
from app.realtime import LIVE_PRICES, ws_manager
from app.schemas import AskRequest, EmailPdfRequest, FeedbackCreate, FertilizerCalcRequest, RecommendRequest, RecommendResponse, WhatIfRequest

router = APIRouter(tags=["advisory"])
UPLOAD_DIR = Path("data/uploads")
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)


@router.post("/recommend", response_model=RecommendResponse)
def recommend(
    req: RecommendRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    result = recommend_crops(
        district=req.district,
        acres=req.acres,
        soil_ph=req.soil_ph,
        rain_mm=req.rain_mm,
        water_source=req.water_source,
        season=req.season,
        live_prices=LIVE_PRICES,
    )
    ranked = result["ranked_crops"]
    top = ranked[0] if ranked else None

    pred = Prediction(
        farm_id=req.farm_id,
        user_id=current_user.id,
        district=req.district,
        top_crop=top["crop"] if top else "none",
        expected_profit=Decimal(str(top["expected_profit"])) if top else Decimal("0.00"),
        worst_profit=Decimal(str(top["worst_profit"])) if top else Decimal("0.00"),
        best_profit=Decimal(str(top["best_profit"])) if top else Decimal("0.00"),
        risk_level=top["risk_level"] if top else "High",
        inputs_json=req.model_dump(),
        results_json=result,
        model_version=result["model_version"],
        data_date=date.fromisoformat(result["data_date"]) if len(result["data_date"]) == 10 else date.today(),
        is_practice=result["is_practice"],
    )
    db.add(pred)
    db.commit()
    db.refresh(pred)
    result["prediction_id"] = pred.id
    return result


@router.post("/what-if", response_model=RecommendResponse)
def what_if_simulate(req: WhatIfRequest, current_user: User = Depends(get_current_user)):
    return recommend_crops(
        district=req.district,
        acres=req.acres,
        soil_ph=req.soil_ph,
        rain_mm=req.rain_mm,
        water_source=req.water_source,
        season=req.season,
        rain_delta_pct=req.rain_delta_pct,
        price_delta_pct=req.price_delta_pct,
        cost_delta_pct=req.cost_delta_pct,
        live_prices=LIVE_PRICES,
    )


@router.get("/predictions")
def list_predictions(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = (
        db.query(Prediction)
        .filter(Prediction.user_id == current_user.id)
        .order_by(Prediction.id.desc())
        .limit(20)
        .all()
    )
    return [
        {
            "id": r.id,
            "district": r.district,
            "top_crop": r.top_crop,
            "expected_profit": float(r.expected_profit),
            "worst_profit": float(r.worst_profit),
            "best_profit": float(r.best_profit),
            "risk_level": r.risk_level,
            "model_version": r.model_version,
            "is_practice": r.is_practice,
            "created_at": r.created_at.isoformat() if r.created_at else None,
        }
        for r in rows
    ]


@router.post("/feedback", status_code=201)
def submit_feedback(
    req: FeedbackCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    pred = db.get(Prediction, req.prediction_id)
    if not pred or pred.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Prediction not found.")
    fb = Feedback(
        prediction_id=req.prediction_id,
        user_id=current_user.id,
        rating=req.rating,
        actual_yield_q=Decimal(str(req.actual_yield_q)) if req.actual_yield_q is not None else None,
        comment=req.comment,
    )
    db.add(fb)
    db.commit()
    db.refresh(fb)
    return {"id": fb.id, "status": "saved"}


@router.post("/disease/screen")
async def screen_disease(
    crop: str = Form(...),
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    img_bytes = await file.read()
    quality_ok, quality_msg = check_image_quality(img_bytes, file.filename or "leaf.jpg")
    if not quality_ok:
        raise HTTPException(status_code=400, detail=quality_msg)

    ext = Path(file.filename or "leaf.jpg").suffix.lower() or ".jpg"
    fname = f"{uuid.uuid4().hex}{ext}"
    save_path = UPLOAD_DIR / fname
    save_path.write_bytes(img_bytes)

    screening = screen_leaf_image(img_bytes, crop)
    conf = float(screening["confidence"])
    needs_expert = screening["needs_expert"] or conf < CONFIDENCE_THRESHOLD
    status_val = "pending_expert" if needs_expert else "auto_resolved"

    case = DiseaseCase(
        user_id=current_user.id,
        crop=crop.lower(),
        image_path=str(save_path),
        predicted_label=screening["predicted_label"],
        confidence=Decimal(str(round(conf, 4))),
        status=status_val,
        quality_ok=True,
        quality_notes=quality_msg,
    )
    db.add(case)
    db.commit()
    db.refresh(case)

    if needs_expert:
        await ws_manager.broadcast("expert_queue", {
            "type": "new_disease_case",
            "case_id": case.id,
            "crop": case.crop,
            "farmer_name": current_user.name,
            "confidence": conf,
            "created_at": datetime.now(timezone.utc).isoformat(),
        })

    return {
        "case_id": case.id,
        "crop": case.crop,
        "predicted_label": case.predicted_label,
        "confidence": conf,
        "status": case.status,
        "needs_expert": needs_expert,
        "green_pct": screening.get("green_pct"),
        "yellow_pct": screening.get("yellow_pct"),
        "brown_pct": screening.get("brown_pct"),
        "fertilizer_to_use": screening.get("fertilizer_to_use", []),
        "how_to_take_care": screening.get("how_to_take_care", []),
        "note": screening["note"],
    }


@router.post("/data/upload-csv")
async def upload_crop_csv(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Allow farmer/TL to upload a crop data CSV (yield/price/soil) and see immediate validation + summary."""
    import io
    import pandas as pd
    if not (file.filename or "").lower().endswith(".csv"):
        raise HTTPException(status_code=400, detail="Please upload a .csv file.")
    raw = await file.read()
    try:
        df = pd.read_csv(io.BytesIO(raw))
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Could not parse CSV: {exc}")

    if df.empty:
        raise HTTPException(status_code=400, detail="Uploaded CSV is empty.")

    save_path = Path("data/uploads") / f"uploaded_{uuid.uuid4().hex[:8]}_{Path(file.filename).name}"
    save_path.write_bytes(raw)

    cols = list(df.columns)
    preview = df.head(5).fillna("").to_dict(orient="records")
    return {
        "filename": file.filename,
        "rows": int(len(df)),
        "columns": cols,
        "preview": preview,
        "saved_to": str(save_path),
        "message": f"Loaded {len(df)} rows with {len(cols)} columns. Ready for analysis.",
    }


@router.post("/report/download-pdf")
def download_pdf_report(
    req: RecommendRequest,
    current_user: User = Depends(get_current_user),
):
    rec = recommend_crops(
        district=req.district,
        acres=req.acres,
        soil_ph=req.soil_ph,
        rain_mm=req.rain_mm,
        water_source=req.water_source,
        season=req.season,
        live_prices=LIVE_PRICES,
    )
    pdf_bytes = generate_advisory_pdf(rec, farmer_name=current_user.name)
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="KrishiProfit_{req.district}_Report.pdf"'},
    )


@router.post("/report/email-pdf")
def email_pdf_report(
    req: EmailPdfRequest,
    current_user: User = Depends(get_current_user),
):
    if "@" not in req.email:
        raise HTTPException(status_code=400, detail="Enter a valid email address.")
    rec = recommend_crops(
        district=req.district,
        acres=req.acres,
        soil_ph=req.soil_ph,
        rain_mm=req.rain_mm,
        water_source=req.water_source,
        season=req.season,
        live_prices=LIVE_PRICES,
    )
    pdf_bytes = generate_advisory_pdf(rec, farmer_name=current_user.name)
    sent, msg = send_pdf_report_email(req.email.strip(), current_user.name, req.district, pdf_bytes)
    if not sent:
        raise HTTPException(status_code=503, detail=f"Could not send email: {msg}")
    return {"status": "sent", "message": msg, "email": req.email}


@router.post("/tools/fertilizer-calculator")
def fertilizer_calculator(req: FertilizerCalcRequest):
    doses_per_acre = {
        "paddy": {"urea_kg": 45, "dap_kg": 25, "mop_kg": 35, "gypsum_kg": 0, "zinc_kg": 10, "seed_kg": 25, "water_days": "Every 3-4 days (2-3 cm standing)"},
        "cotton": {"urea_kg": 50, "dap_kg": 25, "mop_kg": 30, "gypsum_kg": 0, "zinc_kg": 5, "seed_kg": 2, "water_days": "Every 10-12 days"},
        "maize": {"urea_kg": 50, "dap_kg": 30, "mop_kg": 15, "gypsum_kg": 0, "zinc_kg": 10, "seed_kg": 8, "water_days": "Every 7-10 days"},
        "groundnut": {"urea_kg": 15, "dap_kg": 35, "mop_kg": 15, "gypsum_kg": 200, "zinc_kg": 5, "seed_kg": 45, "water_days": "Every 8-10 days (critical at pegging)"},
        "chilli": {"urea_kg": 60, "dap_kg": 35, "mop_kg": 45, "gypsum_kg": 0, "zinc_kg": 10, "seed_kg": 0.6, "water_days": "Drip every 2-3 days"},
    }
    base = doses_per_acre.get(req.crop.lower(), doses_per_acre["paddy"])
    ph_note = "Soil pH is acidic (<5.5): consider agricultural lime." if req.soil_ph < 5.5 else (
        "Soil pH is alkaline (>8.0): consider gypsum & organic manure." if req.soil_ph > 8.0 else "Soil pH is ideal for nutrient uptake."
    )
    return {
        "crop": req.crop,
        "acres": req.acres,
        "urea_kg": round(base["urea_kg"] * req.acres, 1),
        "dap_kg": round(base["dap_kg"] * req.acres, 1),
        "mop_kg": round(base["mop_kg"] * req.acres, 1),
        "gypsum_kg": round(base["gypsum_kg"] * req.acres, 1),
        "zinc_kg": round(base["zinc_kg"] * req.acres, 1),
        "seed_kg": round(base["seed_kg"] * req.acres, 1),
        "irrigation_schedule": base["water_days"],
        "ph_note": ph_note,
    }


@router.get("/disease/cases")
def my_disease_cases(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = (
        db.query(DiseaseCase)
        .filter(DiseaseCase.user_id == current_user.id)
        .order_by(DiseaseCase.id.desc())
        .limit(20)
        .all()
    )
    return [
        {
            "id": r.id,
            "crop": r.crop,
            "predicted_label": r.predicted_label,
            "confidence": float(r.confidence),
            "status": r.status,
            "expert_diagnosis": r.expert_diagnosis,
            "expert_reply": r.expert_reply,
            "created_at": r.created_at.isoformat() if r.created_at else None,
        }
        for r in rows
    ]


@router.post("/ask")
async def ask_question(
    req: AskRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    stop_words = {"can", "use", "how", "what", "when", "where", "which", "for", "the", "and", "with", "this", "that", "from", "into", "about", "crop"}
    q_words = [
        w.strip("?.,!") for w in req.question.lower().split()
        if len(w.strip("?.,!")) >= 3 and w.strip("?.,!") not in stop_words
    ]
    query = db.query(AdvisoryNote).filter(
        AdvisoryNote.approved.is_(True),
        AdvisoryNote.language == req.language,
    )
    if req.crop:
        query = query.filter(AdvisoryNote.crop == req.crop.lower())
    notes = query.all()

    best_note = None
    best_score = 0
    for n in notes:
        haystack = f"{n.crop} {n.topic} {n.content}".lower()
        score = sum(1 for w in q_words if w in haystack)
        if score > best_score:
            best_score = score
            best_note = n

    if best_note and best_score >= 1:
        q_row = Question(
            user_id=current_user.id,
            language=req.language,
            question_text=req.question,
            answer_text=best_note.content,
            source_citation=f"{best_note.source_name} ({best_note.source_page or 'verified'})",
            escalated=False,
        )
        db.add(q_row)
        db.commit()
        db.refresh(q_row)
        return {
            "question_id": q_row.id,
            "answered": True,
            "escalated": False,
            "answer": q_row.answer_text,
            "source": q_row.source_citation,
        }

    # No verified match -> never guess; escalate to agriculture officer
    fallback_msg = {
        "en": "No verified advisory note covers this question. Please ask an agriculture officer — your question has been escalated to our agronomist queue.",
        "hi": "इस प्रश्न के लिए कोई सत्यापित सलाह नोट उपलब्ध नहीं है। कृपया कृषि अधिकारी से पूछें — आपका प्रश्न विशेषज्ञ को भेज दिया गया है।",
        "kn": "ಈ ಪ್ರಶ್ನೆಗೆ ಪರಿಶೀಲಿಸಿದ ಸಲಹಾ ಟಿಪ್ಪಣಿ ಲಭ್ಯವಿಲ್ಲ. ದಯವಿಟ್ಟು ಕೃಷಿ ಅಧಿಕಾರಿಯನ್ನು ಕೇಳಿ — ನಿಮ್ಮ ಪ್ರಶ್ನೆಯನ್ನು ತಜ್ಞರಿಗೆ ಕಳುಹಿಸಲಾಗಿದೆ.",
    }.get(req.language, "Please ask an agriculture officer.")

    q_row = Question(
        user_id=current_user.id,
        language=req.language,
        question_text=req.question,
        answer_text=fallback_msg,
        source_citation=None,
        escalated=True,
    )
    db.add(q_row)
    db.commit()
    db.refresh(q_row)

    await ws_manager.broadcast("expert_queue", {
        "type": "new_question",
        "question_id": q_row.id,
        "farmer_name": current_user.name,
        "language": req.language,
        "question_text": req.question,
        "created_at": datetime.now(timezone.utc).isoformat(),
    })

    return {
        "question_id": q_row.id,
        "answered": False,
        "escalated": True,
        "answer": fallback_msg,
        "source": None,
    }


@router.get("/questions")
def my_questions(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = (
        db.query(Question)
        .filter(Question.user_id == current_user.id)
        .order_by(Question.id.desc())
        .limit(20)
        .all()
    )
    return [
        {
            "id": r.id,
            "question_text": r.question_text,
            "answer_text": r.answer_text,
            "source_citation": r.source_citation,
            "escalated": r.escalated,
            "expert_reply": r.expert_reply,
            "created_at": r.created_at.isoformat() if r.created_at else None,
        }
        for r in rows
    ]
