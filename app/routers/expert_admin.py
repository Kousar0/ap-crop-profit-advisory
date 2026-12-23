"""Agronomist expert queue, advisory notes, and Admin management routes."""
from datetime import datetime, timezone
from decimal import Decimal
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.auth import require_role
from app.database import get_db
from app.ml.engine import reload_bundle
from app.ml.train import train_models
from app.models import (
    AdvisoryNote,
    AuditLog,
    DiseaseCase,
    Feedback,
    ModelVersion,
    Notification,
    Question,
    User,
)
from app.realtime import ws_manager
from app.schemas import BroadcastAlertRequest, ExpertReplyRequest, NoteCreate, RoleUpdateRequest

router = APIRouter(tags=["expert-and-admin"])


@router.get("/expert/queue")
def expert_queue(
    current_user: User = Depends(require_role("agronomist", "admin")),
    db: Session = Depends(get_db),
):
    disease_cases = (
        db.query(DiseaseCase)
        .filter(DiseaseCase.status == "pending_expert")
        .order_by(DiseaseCase.id.desc())
        .all()
    )
    questions = (
        db.query(Question)
        .filter(Question.escalated.is_(True), Question.expert_reply.is_(None))
        .order_by(Question.id.desc())
        .all()
    )
    return {
        "disease_cases": [
            {
                "id": c.id,
                "user_id": c.user_id,
                "crop": c.crop,
                "predicted_label": c.predicted_label,
                "confidence": float(c.confidence),
                "image_path": c.image_path,
                "created_at": c.created_at.isoformat() if c.created_at else None,
            }
            for c in disease_cases
        ],
        "questions": [
            {
                "id": q.id,
                "user_id": q.user_id,
                "language": q.language,
                "question_text": q.question_text,
                "created_at": q.created_at.isoformat() if q.created_at else None,
            }
            for q in questions
        ],
    }


@router.post("/expert/disease/{case_id}/reply")
async def reply_disease_case(
    case_id: int,
    req: ExpertReplyRequest,
    current_user: User = Depends(require_role("agronomist", "admin")),
    db: Session = Depends(get_db),
):
    case = db.get(DiseaseCase, case_id)
    if not case:
        raise HTTPException(status_code=404, detail="Disease case not found.")

    case.expert_id = current_user.id
    case.expert_diagnosis = req.diagnosis or case.predicted_label
    case.expert_reply = req.reply
    case.status = "expert_replied"
    case.replied_at = datetime.now(timezone.utc)

    notif = Notification(
        user_id=case.user_id,
        kind="expert_reply",
        title=f"Agronomist replied on {case.crop} leaf case #{case.id}",
        message=f"Diagnosis: {case.expert_diagnosis}. Advice: {req.reply}",
    )
    db.add(notif)
    db.add(AuditLog(user_id=current_user.id, action="expert_disease_reply", details_json={"case_id": case.id}))
    db.commit()

    await ws_manager.broadcast(f"notifications:{case.user_id}", {
        "type": "notification",
        "kind": "expert_reply",
        "title": notif.title,
        "message": notif.message,
        "created_at": datetime.now(timezone.utc).isoformat(),
    })
    return {"status": "replied", "case_id": case.id}


@router.post("/expert/question/{question_id}/reply")
async def reply_question(
    question_id: int,
    req: ExpertReplyRequest,
    current_user: User = Depends(require_role("agronomist", "admin")),
    db: Session = Depends(get_db),
):
    q = db.get(Question, question_id)
    if not q:
        raise HTTPException(status_code=404, detail="Question not found.")

    q.expert_reply = req.reply
    notif = Notification(
        user_id=q.user_id,
        kind="expert_reply",
        title=f"Agronomist answered your question #{q.id}",
        message=req.reply,
    )
    db.add(notif)
    db.commit()

    await ws_manager.broadcast(f"notifications:{q.user_id}", {
        "type": "notification",
        "kind": "expert_reply",
        "title": notif.title,
        "message": notif.message,
        "created_at": datetime.now(timezone.utc).isoformat(),
    })
    return {"status": "replied", "question_id": q.id}


@router.get("/expert/notes")
def list_notes(
    current_user: User = Depends(require_role("agronomist", "admin")),
    db: Session = Depends(get_db),
):
    notes = db.query(AdvisoryNote).order_by(AdvisoryNote.id.desc()).all()
    return [
        {
            "id": n.id,
            "crop": n.crop,
            "topic": n.topic,
            "language": n.language,
            "content": n.content,
            "source_name": n.source_name,
            "source_page": n.source_page,
            "approved": n.approved,
        }
        for n in notes
    ]


@router.post("/expert/notes", status_code=201)
def create_note(
    req: NoteCreate,
    current_user: User = Depends(require_role("agronomist", "admin")),
    db: Session = Depends(get_db),
):
    note = AdvisoryNote(
        crop=req.crop.lower(),
        topic=req.topic,
        language=req.language,
        content=req.content,
        source_name=req.source_name,
        source_page=req.source_page,
        approved=req.approved,
        approved_by=current_user.id if req.approved else None,
    )
    db.add(note)
    db.commit()
    db.refresh(note)
    return {"id": note.id, "approved": note.approved}


@router.post("/expert/notes/{note_id}/approve")
def approve_note(
    note_id: int,
    current_user: User = Depends(require_role("agronomist", "admin")),
    db: Session = Depends(get_db),
):
    note = db.get(AdvisoryNote, note_id)
    if not note:
        raise HTTPException(status_code=404, detail="Note not found.")
    note.approved = True
    note.approved_by = current_user.id
    db.commit()
    return {"id": note.id, "approved": True}


@router.get("/admin/overview")
def admin_overview(
    current_user: User = Depends(require_role("admin")),
    db: Session = Depends(get_db),
):
    users = db.query(User).all()
    models = db.query(ModelVersion).order_by(ModelVersion.id.desc()).all()
    feedbacks = db.query(Feedback).order_by(Feedback.id.desc()).limit(20).all()
    audits = db.query(AuditLog).order_by(AuditLog.id.desc()).limit(25).all()
    return {
        "users": [
            {"id": u.id, "name": u.name, "phone": u.phone, "role": u.role, "language": u.language, "is_active": u.is_active}
            for u in users
        ],
        "model_versions": [
            {
                "id": m.id,
                "version_tag": m.version_tag,
                "model_type": m.model_type,
                "mae": float(m.mae),
                "rmse": float(m.rmse),
                "baseline_mae": float(m.baseline_mae),
                "is_active": m.is_active,
                "is_practice": m.is_practice,
            }
            for m in models
        ],
        "feedback_summary": {
            "count": len(feedbacks),
            "avg_rating": round(sum(f.rating for f in feedbacks) / len(feedbacks), 2) if feedbacks else 0.0,
        },
        "audit_logs": [
            {
                "id": a.id,
                "action": a.action,
                "details": a.details_json,
                "created_at": a.created_at.isoformat() if a.created_at else None,
            }
            for a in audits
        ],
    }


@router.post("/admin/retrain")
def admin_retrain(
    current_user: User = Depends(require_role("admin")),
    db: Session = Depends(get_db),
):
    bundle = train_models("data")
    reload_bundle()
    m = bundle["metrics"]
    db.query(ModelVersion).update({ModelVersion.is_active: False})
    tag = f"{bundle['version_tag']}-{int(datetime.now().timestamp())}"
    mv = ModelVersion(
        version_tag=tag,
        model_type=bundle["model_type"],
        mae=Decimal(str(m["selected_mae"])),
        rmse=Decimal(str(m["selected_rmse"])),
        baseline_mae=Decimal(str(m["baseline_mae"])),
        is_active=True,
        is_practice=bundle.get("is_practice", True),
    )
    db.add(mv)
    db.add(AuditLog(user_id=current_user.id, action="model_retrained", details_json=m))
    db.commit()
    return {"version_tag": tag, "metrics": m}


@router.patch("/admin/users/{user_id}/role")
def update_user_role(
    user_id: int,
    req: RoleUpdateRequest,
    current_user: User = Depends(require_role("admin")),
    db: Session = Depends(get_db),
):
    target = db.get(User, user_id)
    if not target:
        raise HTTPException(status_code=404, detail="User not found.")
    target.role = req.role
    target.is_active = req.is_active
    db.add(AuditLog(user_id=current_user.id, action="user_role_updated", details_json={"target_id": user_id, "role": req.role, "is_active": req.is_active}))
    db.commit()
    return {"id": target.id, "role": target.role, "is_active": target.is_active}


@router.post("/admin/models/{model_id}/activate")
def activate_model(
    model_id: int,
    current_user: User = Depends(require_role("admin")),
    db: Session = Depends(get_db),
):
    mv = db.get(ModelVersion, model_id)
    if not mv:
        raise HTTPException(status_code=404, detail="Model version not found.")
    db.query(ModelVersion).update({ModelVersion.is_active: False})
    mv.is_active = True
    db.add(AuditLog(user_id=current_user.id, action="model_activated", details_json={"version_tag": mv.version_tag}))
    db.commit()
    return {"id": mv.id, "version_tag": mv.version_tag, "is_active": True}


@router.post("/admin/broadcast-alert")
async def broadcast_alert(
    req: BroadcastAlertRequest,
    current_user: User = Depends(require_role("admin", "agronomist")),
    db: Session = Depends(get_db),
):
    farmers = db.query(User).filter(User.role == "farmer", User.is_active.is_(True)).all()
    for f in farmers:
        db.add(Notification(user_id=f.id, kind=req.kind, title=req.title, message=req.message))
    db.add(AuditLog(user_id=current_user.id, action="broadcast_alert", details_json={"title": req.title, "recipients": len(farmers)}))
    db.commit()
    for f in farmers:
        await ws_manager.broadcast(f"notifications:{f.id}", {
            "type": "notification",
            "kind": req.kind,
            "title": req.title,
            "message": req.message,
            "created_at": datetime.now(timezone.utc).isoformat(),
        })
    return {"status": "sent", "recipients": len(farmers)}
