"""Real-time weather, mandi price stream, notifications, and WebSocket endpoints."""
from fastapi import APIRouter, Depends, WebSocket, WebSocketDisconnect
import httpx
from sqlalchemy.orm import Session
from app.auth import get_current_user
from app.database import get_db
from app.ml.data_gen import KARNATAKA_DISTRICTS
from app.models import MarketPrice, Notification, User
from app.realtime import LIVE_PRICES, fetch_open_meteo_weather, ws_manager

router = APIRouter(tags=["realtime"])


@router.get("/realtime/districts")
def list_districts():
    return [
        {"district": d, "lat": lat, "lon": lon, "avg_rain_mm": rain}
        for d, (lat, lon, rain) in KARNATAKA_DISTRICTS.items()
    ]


@router.get("/realtime/daylight/{district}")
async def get_daylight_info(district: str):
    """Fetch live Sunrise, Sunset, and Day Length from sunrise-sunset.org API."""
    lat, lon, _ = KARNATAKA_DISTRICTS.get(district, (16.3067, 80.4365, 860.0))
    try:
        async with httpx.AsyncClient(timeout=4.0) as client:
            r = await client.get(f"https://api.sunrise-sunset.org/json?lat={lat}&lng={lon}&formatted=1")
            r.raise_for_status()
            res = r.json().get("results", {})
            return {
                "district": district,
                "sunrise_utc": res.get("sunrise", "00:45 AM"),
                "sunset_utc": res.get("sunset", "12:15 PM"),
                "day_length": res.get("day_length", "11:30:00"),
                "best_spray_window": "6:00 AM - 9:30 AM & 4:30 PM - 6:00 PM (low wind & sun)",
                "source": "sunrise-sunset.org Live API",
            }
    except Exception:
        return {
            "district": district,
            "sunrise_utc": "00:45 AM",
            "sunset_utc": "12:15 PM",
            "day_length": "11:30:00",
            "best_spray_window": "6:00 AM - 9:30 AM & 4:30 PM - 6:00 PM",
            "source": "Cached AP Solar Schedule",
        }


@router.get("/realtime/ap-schemes")
def get_ap_schemes():
    """Andhra Pradesh Farmer Welfare Schemes, MSP & Official Helplines."""
    return {
        "helplines": [
            {"name": "AP Rythu Bharosa Kendra (RBK) Helpline", "number": "155251"},
            {"name": "Kisan Call Center (All India)", "number": "1800-180-1551"},
            {"name": "e-NAM Mandi Support", "number": "1800-270-0224"},
        ],
        "schemes": [
            {"title": "YSR Rythu Bharosa – PM KISAN", "benefit": "Direct annual financial support for seed & fertilizer input costs."},
            {"title": "PMFBY Crop Insurance", "benefit": "Low-premium insurance against drought, flood, and cyclone damage."},
            {"title": "e-NAM APMC Online Trading", "benefit": "Transparent mandi bidding across Andhra Pradesh APMCs (Guntur, Kurnool, Vijayawada)."},
            {"title": "Soil Health Card (SHC)", "benefit": "Free soil pH & NPK testing at local Rythu Bharosa Kendras (RBKs)."},
        ],
    }


@router.get("/realtime/weather/{district}")
async def get_live_weather(district: str, db: Session = Depends(get_db)):
    w = await fetch_open_meteo_weather(district, db)
    alerts = []
    if w.get("forecast_7d_rain_mm", 0) >= 60:
        alerts.append({"level": "warning", "text": f"Heavy 7-day rain ({w['forecast_7d_rain_mm']} mm) — ensure field drainage."})
    elif w.get("forecast_7d_rain_mm", 0) <= 5:
        alerts.append({"level": "info", "text": "Dry week ahead (<5 mm rain) — plan supplemental irrigation."})
    if w.get("temp_c", 27) >= 36:
        alerts.append({"level": "warning", "text": f"High heat ({w['temp_c']}°C) — irrigate early morning or evening."})
    if not alerts:
        alerts.append({"level": "ok", "text": "Weather conditions are favorable for field operations."})
    w["advisory_alerts"] = alerts
    return w


@router.get("/realtime/market")
def get_live_market(db: Session = Depends(get_db)):
    recent = (
        db.query(MarketPrice)
        .order_by(MarketPrice.price_date.desc())
        .limit(60)
        .all()
    )
    return {
        "live_ticks": [
            {"crop": crop, "modal_price": price, "market": "Andhra Pradesh APMC Live Feed", "is_practice": True}
            for crop, price in LIVE_PRICES.items()
        ],
        "history": [
            {
                "crop": r.crop,
                "district": r.district,
                "market": r.market,
                "price_date": r.price_date.isoformat(),
                "modal_price": float(r.modal_price),
                "is_practice": r.is_practice,
            }
            for r in recent
        ],
    }


@router.get("/notifications")
def get_notifications(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = (
        db.query(Notification)
        .filter(Notification.user_id == current_user.id)
        .order_by(Notification.id.desc())
        .limit(30)
        .all()
    )
    return [
        {
            "id": n.id,
            "kind": n.kind,
            "title": n.title,
            "message": n.message,
            "is_read": n.is_read,
            "created_at": n.created_at.isoformat() if n.created_at else None,
        }
        for n in rows
    ]


@router.post("/notifications/{notif_id}/read")
def mark_read(notif_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    n = db.get(Notification, notif_id)
    if n and n.user_id == current_user.id:
        n.is_read = True
        db.commit()
    return {"status": "ok"}


@router.websocket("/ws/market")
async def ws_market(websocket: WebSocket):
    await ws_manager.connect("market", websocket)
    try:
        await websocket.send_json({
            "type": "market_snapshot",
            "ticks": [
                {"crop": c, "modal_price": p, "change_pct": 0.0, "market": "Andhra Pradesh APMC Live Feed", "is_practice": True}
                for c, p in LIVE_PRICES.items()
            ],
        })
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        ws_manager.disconnect("market", websocket)


@router.websocket("/ws/notifications/{user_id}")
async def ws_notifications(websocket: WebSocket, user_id: int):
    channel = f"notifications:{user_id}"
    await ws_manager.connect(channel, websocket)
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        ws_manager.disconnect(channel, websocket)


@router.websocket("/ws/expert-queue")
async def ws_expert_queue(websocket: WebSocket):
    await ws_manager.connect("expert_queue", websocket)
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        ws_manager.disconnect("expert_queue", websocket)
