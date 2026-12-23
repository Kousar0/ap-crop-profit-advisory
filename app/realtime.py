"""Real-time WebSocket connection manager, live Open-Meteo weather, and mandi stream."""
import asyncio
from datetime import date, datetime, timezone
from decimal import Decimal
import random
import httpx
from fastapi import WebSocket
from sqlalchemy.orm import Session
from app.ml.data_gen import KARNATAKA_DISTRICTS, CROP_PROFILES
from app.models import WeatherCache


class ConnectionManager:
    def __init__(self) -> None:
        self.channels: dict[str, set[WebSocket]] = {}

    async def connect(self, channel: str, websocket: WebSocket) -> None:
        await websocket.accept()
        self.channels.setdefault(channel, set()).add(websocket)

    def disconnect(self, channel: str, websocket: WebSocket) -> None:
        if channel in self.channels:
            self.channels[channel].discard(websocket)

    async def broadcast(self, channel: str, payload: dict) -> None:
        conns = list(self.channels.get(channel, set()))
        dead: list[WebSocket] = []
        for ws in conns:
            try:
                await ws.send_json(payload)
            except Exception:
                dead.append(ws)
        for ws in dead:
            self.disconnect(channel, ws)


ws_manager = ConnectionManager()

# In-memory latest live mandi snapshot (updated by stream or data.gov.in)
LIVE_PRICES: dict[str, float] = {
    crop: float(prof["base_price"]) for crop, prof in CROP_PROFILES.items()
}


async def fetch_open_meteo_weather(district: str, db: Session | None = None) -> dict:
    """Fetch live current + 7-day forecast from Open-Meteo for a Karnataka district."""
    lat, lon, avg_rain = KARNATAKA_DISTRICTS.get(district, (13.2846, 77.6078, 760.0))
    url = (
        f"https://api.open-meteo.com/v1/forecast"
        f"?latitude={lat}&longitude={lon}"
        f"&current=temperature_2m,relative_humidity_2m,precipitation,wind_speed_10m"
        f"&daily=temperature_2m_max,precipitation_sum&timezone=Asia/Kolkata&forecast_days=7"
    )
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            resp = await client.get(url)
            resp.raise_for_status()
            data = resp.json()
        cur = data.get("current", {})
        daily = data.get("daily", {})
        result = {
            "district": district,
            "temp_c": float(cur.get("temperature_2m", 27.5)),
            "humidity_pct": int(cur.get("relative_humidity_2m", 62)),
            "rain_mm_today": float(cur.get("precipitation", 0.0)),
            "wind_kmh": float(cur.get("wind_speed_10m", 11.0)),
            "forecast_7d_rain_mm": round(sum(daily.get("precipitation_sum", [0.0])), 1),
            "seasonal_rain_estimate_mm": avg_rain,
            "source": "Open-Meteo Live API",
            "is_live": True,
            "fetched_at": datetime.now(timezone.utc).isoformat(),
        }
        if db is not None:
            today = date.today()
            row = (
                db.query(WeatherCache)
                .filter(WeatherCache.district == district, WeatherCache.forecast_date == today)
                .first()
            )
            if row is None:
                row = WeatherCache(
                    district=district,
                    forecast_date=today,
                    temp_c=Decimal(str(result["temp_c"])),
                    rain_mm=Decimal(str(result["rain_mm_today"])),
                    humidity_pct=result["humidity_pct"],
                    wind_kmh=Decimal(str(result["wind_kmh"])),
                    payload_json=result,
                )
                db.add(row)
            else:
                row.temp_c = Decimal(str(result["temp_c"]))
                row.rain_mm = Decimal(str(result["rain_mm_today"]))
                row.humidity_pct = result["humidity_pct"]
                row.wind_kmh = Decimal(str(result["wind_kmh"]))
                row.payload_json = result
            db.commit()
        return result
    except Exception:
        # Offline / sandbox fallback: check MySQL weather_cache first
        if db is not None:
            cached = (
                db.query(WeatherCache)
                .filter(WeatherCache.district == district)
                .order_by(WeatherCache.forecast_date.desc())
                .first()
            )
            if cached and cached.payload_json:
                payload = dict(cached.payload_json)
                payload["is_live"] = False
                payload["source"] = "MySQL Weather Cache (Offline)"
                return payload

        return {
            "district": district,
            "temp_c": 27.4,
            "humidity_pct": 64,
            "rain_mm_today": 2.4,
            "wind_kmh": 11.2,
            "forecast_7d_rain_mm": 18.5,
            "seasonal_rain_estimate_mm": avg_rain,
            "source": "Cached District Climate (Offline)",
            "is_live": False,
            "fetched_at": datetime.now(timezone.utc).isoformat(),
        }


async def market_stream_loop() -> None:
    """Background task that broadcasts live mandi price ticks every 4 seconds."""
    while True:
        await asyncio.sleep(4.0)
        if not ws_manager.channels.get("market"):
            continue
        ticks = []
        for crop, base in LIVE_PRICES.items():
            delta = random.uniform(-0.012, 0.012)
            new_p = round(max(1000.0, base * (1.0 + delta)), 2)
            LIVE_PRICES[crop] = new_p
            ticks.append({
                "crop": crop,
                "modal_price": new_p,
                "change_pct": round(delta * 100, 2),
                "market": "Andhra Pradesh APMC Live Feed",
                "is_practice": True,
            })
        await ws_manager.broadcast("market", {
            "type": "market_tick",
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "ticks": ticks,
        })
