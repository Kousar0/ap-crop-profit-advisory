"""Synthetic Andhra Pradesh practice data generator, 26 AP districts, and unit conversion utilities."""
from datetime import date, timedelta
import numpy as np
import pandas as pd

HECTARE_TO_ACRE = 2.47105

# All 26 Districts of Andhra Pradesh: (lat, lon, avg_kharif_rain_mm)
AP_DISTRICTS: dict[str, tuple[float, float, float]] = {
    "Anantapuramu": (14.6819, 77.6006, 550.0),
    "Annamayya": (14.0617, 78.7511, 680.0),
    "Alluri Sitharama Raju": (17.7810, 82.0080, 1280.0),
    "Anakapalli": (17.6913, 83.0039, 1080.0),
    "Bapatla": (15.9044, 80.4675, 910.0),
    "Chittoor": (13.2172, 79.1003, 830.0),
    "Dr. B.R. Ambedkar Konaseema": (16.5787, 82.0061, 1140.0),
    "East Godavari": (17.0005, 81.8040, 1120.0),
    "Eluru": (16.7107, 81.0952, 1020.0),
    "Guntur": (16.3067, 80.4365, 860.0),
    "Kakinada": (16.9891, 82.2475, 1110.0),
    "Krishna": (16.1755, 81.1350, 990.0),
    "Kurnool": (15.8281, 78.0373, 640.0),
    "Nandyal": (15.4786, 78.4831, 670.0),
    "NTR": (16.5062, 80.6480, 950.0),
    "Palnadu": (16.2359, 80.0545, 760.0),
    "Parvathipuram Manyam": (18.7836, 83.4258, 1190.0),
    "Prakasam": (15.5057, 80.0499, 790.0),
    "Sri Potti Sriramulu Nellore": (14.4426, 79.9865, 980.0),
    "Sri Sathya Sai": (14.1670, 77.8095, 570.0),
    "Srikakulam": (18.2949, 83.8938, 1160.0),
    "Tirupati": (13.6288, 79.4192, 920.0),
    "Visakhapatnam": (17.6868, 83.2185, 1100.0),
    "Vizianagaram": (18.1067, 83.3956, 1130.0),
    "West Godavari": (16.7107, 81.5318, 1080.0),
    "YSR Kadapa": (14.4673, 78.8242, 650.0),
}

# Keep alias for backward compatibility
KARNATAKA_DISTRICTS = AP_DISTRICTS

CROP_PROFILES = {
    "paddy": {
        "name_en": "Paddy (Rice)",
        "name_te": "వరి (Paddy)",
        "name_hi": "धान (चावल)",
        "name_kn": "ಭತ್ತ",
        "base_yield_q": 24.0,
        "ideal_rain": 1050.0,
        "base_price": 2320.0,
        "base_cost": 26000.0,
        "ph_min": 5.0,
        "ph_max": 8.0,
        "rain_min_mm": 750,
        "rain_max_mm": 1600,
        "water_need": "high",
    },
    "cotton": {
        "name_en": "Cotton",
        "name_te": "పత్తి (Cotton)",
        "name_hi": "कपास",
        "name_kn": "ಹತ್ತಿ",
        "base_yield_q": 9.5,
        "ideal_rain": 750.0,
        "base_price": 7100.0,
        "base_cost": 29000.0,
        "ph_min": 5.8,
        "ph_max": 8.4,
        "rain_min_mm": 500,
        "rain_max_mm": 1200,
        "water_need": "medium",
    },
    "maize": {
        "name_en": "Maize (Corn)",
        "name_te": "మొక్కజొన్న (Maize)",
        "name_hi": "मक्का",
        "name_kn": "ಮೆಕ್ಕೆಜೋಳ",
        "base_yield_q": 23.0,
        "ideal_rain": 800.0,
        "base_price": 2250.0,
        "base_cost": 23000.0,
        "ph_min": 5.5,
        "ph_max": 7.8,
        "rain_min_mm": 480,
        "rain_max_mm": 1250,
        "water_need": "medium",
    },
    "groundnut": {
        "name_en": "Groundnut",
        "name_te": "వేరుశనగ (Groundnut)",
        "name_hi": "मूंगफली",
        "name_kn": "ಶೇಂಗಾ",
        "base_yield_q": 8.8,
        "ideal_rain": 620.0,
        "base_price": 6350.0,
        "base_cost": 26500.0,
        "ph_min": 5.5,
        "ph_max": 7.8,
        "rain_min_mm": 420,
        "rain_max_mm": 1050,
        "water_need": "low",
    },
    "chilli": {
        "name_en": "Chilli (Guntur)",
        "name_te": "మిరప (Chilli)",
        "name_hi": "मिर्च",
        "name_kn": "ಮೆಣಸಿನಕಾಯಿ",
        "base_yield_q": 14.0,
        "ideal_rain": 780.0,
        "base_price": 13500.0,
        "base_cost": 68000.0,
        "ph_min": 5.8,
        "ph_max": 7.6,
        "rain_min_mm": 550,
        "rain_max_mm": 1150,
        "water_need": "medium",
    },
}

# Farmer-friendly Fertilizer & Care Guide per crop (clearly marked as practice/advisory guide)
CROP_CARE_GUIDES = {
    "paddy": {
        "fertilizer_plan": [
            "Basal (at transplanting): 25 kg DAP + 20 kg MOP (Potash) per acre.",
            "Top-dressing 1 (20–25 days): 25 kg Urea + 10 kg Zinc Sulphate if leaves look pale.",
            "Top-dressing 2 (45–50 days, panicle initiation): 20 kg Urea + 15 kg MOP per acre.",
        ],
        "care_steps": [
            "Keep 2–3 cm standing water during early vegetative stage; drain excess water before harvest.",
            "Remove weeds at 20 and 40 days after transplanting.",
            "Watch for Stem Borer and Leaf Folder; use pheromone traps (4/acre) before spraying.",
        ],
    },
    "cotton": {
        "fertilizer_plan": [
            "Basal (at sowing): 25 kg DAP + 15 kg MOP per acre.",
            "30–35 days: 25 kg Urea per acre after weeding.",
            "60–65 days (square/boll formation): 25 kg Urea + 15 kg MOP + Magnesium Sulphate foliar spray if leaves redden.",
        ],
        "care_steps": [
            "Maintain 90x60 cm spacing and avoid waterlogging in black cotton soils.",
            "Install yellow sticky traps for Whitefly and pheromone traps for Pink Bollworm.",
            "Pick clean, dry bolls in the morning hours for better mandi grade.",
        ],
    },
    "maize": {
        "fertilizer_plan": [
            "Basal (at sowing): 30 kg DAP + 15 kg MOP per acre.",
            "Knee-high stage (25–30 days): 30 kg Urea per acre.",
            "Tasseling stage (45–50 days): 20 kg Urea per acre.",
        ],
        "care_steps": [
            "Irrigate at critical stages: knee-high, tasseling, and grain filling.",
            "Inspect leaf whorls weekly for Fall Armyworm; apply neem-based spray early if needed.",
            "Provide proper drainage during heavy monsoon rain.",
        ],
    },
    "groundnut": {
        "fertilizer_plan": [
            "Basal (at sowing): 15 kg Urea + 35 kg SSP (Single Super Phosphate) + 15 kg MOP per acre.",
            "Flowering / Pegging (30–35 days): Apply 200 kg/acre Gypsum near root zone for healthy pod filling.",
        ],
        "care_steps": [
            "Do not disturb soil after pegging starts (35 days); hand-weed gently before flowering.",
            "Avoid excess nitrogen; treat seeds with Rhizobium before sowing.",
            "Check underside of leaves for Tikka leaf spot and Rust.",
        ],
    },
    "chilli": {
        "fertilizer_plan": [
            "Basal (at transplanting): 35 kg DAP + 25 kg MOP + 5 tons well-rotted FYM per acre.",
            "30 & 60 days: Split apply 30 kg Urea + 20 kg MOP per acre.",
            "Flowering/fruiting: Boron + Calcium spray helps reduce flower drop.",
        ],
        "care_steps": [
            "Use raised beds or drip irrigation to prevent root rot and wilt.",
            "Monitor for Thrips and Mites (leaf curling); use blue/yellow sticky traps.",
            "Harvest ripe red pods and dry on clean tarpaulins to prevent aflatoxin.",
        ],
    },
}


def kg_per_ha_to_q_per_acre(kg_per_ha: float) -> float:
    """Convert kg/hectare to quintals/acre (1 quintal = 100 kg, 1 ha = 2.47105 acres)."""
    return round(kg_per_ha / (100.0 * HECTARE_TO_ACRE), 4)


def generate_practice_datasets(out_dir: str = "data") -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Generate synthetic Andhra Pradesh yield, market price, and cost CSVs for development."""
    rng = np.random.default_rng(42)

    yield_rows = []
    for year in range(2016, 2026):
        for district, (_, _, avg_rain) in AP_DISTRICTS.items():
            for season in ("kharif", "rabi"):
                season_factor = 1.0 if season == "kharif" else 0.72
                rain = float(np.clip(rng.normal(avg_rain * season_factor, 95.0), 320.0, 1550.0))
                for crop, prof in CROP_PROFILES.items():
                    rain_fit = max(0.45, 1.0 - abs(rain - prof["ideal_rain"]) / 1150.0)
                    tech_trend = 1.0 + 0.015 * (year - 2016)
                    y_val = prof["base_yield_q"] * rain_fit * tech_trend * rng.normal(1.0, 0.07)
                    yield_rows.append({
                        "year": year,
                        "district": district,
                        "season": season,
                        "crop": crop,
                        "rain_mm": round(rain, 1),
                        "yield_q_per_acre": round(max(1.5, y_val), 2),
                        "source": "Synthetic AP Practice Data",
                        "is_practice": True,
                    })

    price_rows = []
    today = date.today()
    for day_offset in range(0, 150, 3):
        d = today - timedelta(days=day_offset)
        for district in ("Guntur", "Kurnool", "Anantapuramu", "East Godavari", "Krishna", "NTR", "Prakasam", "Chittoor"):
            for crop, prof in CROP_PROFILES.items():
                seasonal = 1.0 + 0.08 * np.sin((d.timetuple().tm_yday / 365.0) * 2 * np.pi)
                modal = prof["base_price"] * seasonal * rng.normal(1.0, 0.06)
                price_rows.append({
                    "crop": crop,
                    "district": district,
                    "market": f"{district} APMC",
                    "variety": "FAQ",
                    "price_date": d.isoformat(),
                    "min_price": round(modal * 0.90, 2),
                    "modal_price": round(modal, 2),
                    "max_price": round(modal * 1.12, 2),
                    "source": "Synthetic AP Practice Data",
                    "is_practice": True,
                })

    cost_rows = []
    for year in range(2020, 2026):
        infl = 1.0 + 0.035 * (year - 2020)
        for crop, prof in CROP_PROFILES.items():
            cost_rows.append({
                "crop": crop,
                "state": "Andhra Pradesh",
                "year": year,
                "cost_per_acre": round(prof["base_cost"] * infl, 2),
                "source": "Synthetic AP Practice Data",
                "is_practice": True,
            })

    df_y = pd.DataFrame(yield_rows)
    df_p = pd.DataFrame(price_rows)
    df_c = pd.DataFrame(cost_rows)

    df_y.to_csv(f"{out_dir}/practice_yield.csv", index=False)
    df_p.to_csv(f"{out_dir}/practice_prices.csv", index=False)
    df_c.to_csv(f"{out_dir}/practice_costs.csv", index=False)
    return df_y, df_p, df_c
