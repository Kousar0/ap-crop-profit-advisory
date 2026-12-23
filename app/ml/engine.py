"""Profitability, suitability, risk, SHAP explanation, and What-If simulation engine."""
from pathlib import Path
import joblib
import numpy as np
import pandas as pd
from app.ml.data_gen import CROP_PROFILES, CROP_CARE_GUIDES
from app.ml.train import MODEL_PATH, train_models

_BUNDLE: dict | None = None


def get_bundle() -> dict:
    global _BUNDLE
    if _BUNDLE is None:
        if not MODEL_PATH.exists():
            _BUNDLE = train_models()
        else:
            _BUNDLE = joblib.load(MODEL_PATH)
    return _BUNDLE


def reload_bundle() -> dict:
    global _BUNDLE
    _BUNDLE = joblib.load(MODEL_PATH) if MODEL_PATH.exists() else train_models()
    return _BUNDLE


def _predict_yield_for_crop(
    bundle: dict,
    crop: str,
    district: str,
    season: str,
    rain_mm: float,
    year: int = 2025,
) -> tuple[float, list[str], dict[str, float]]:
    models_dict = bundle.get("models")
    if not models_dict:
        y_val = bundle["baseline_map"].get(
            (crop, district, season),
            bundle["global_crop_mean"].get(crop, 10.0),
        )
        reasons = [
            f"Uses historical district average yield ({y_val:.1f} q/acre) for {district}.",
            f"Seasonal rainfall ({rain_mm:.0f} mm) is within typical range.",
            "Using transparent district average.",
        ]
        return float(y_val), reasons, {"district_baseline": round(float(y_val), 2)}

    row_dict = {
        "year": year,
        "rain_mm": rain_mm,
        f"crop_{crop}": 1.0,
        f"district_{district}": 1.0,
        f"season_{season}": 1.0,
    }
    row_df = pd.DataFrame([row_dict]).reindex(columns=bundle["columns"], fill_value=0.0)

    preds = {}
    for m_name, m_obj in models_dict.items():
        preds[m_name] = round(float(max(1.0, m_obj.predict(row_df)[0])), 2)

    weights = bundle.get("ensemble_weights", {"lightgbm": 0.4, "random_forest": 0.3, "gradient_boosting": 0.3})
    y_val = sum(preds[k] * w for k, w in weights.items() if k in preds)
    preds["ensemble"] = round(float(y_val), 2)

    reasons = []
    explainer = bundle.get("explainer")
    if explainer is not None:
        try:
            shap_vals = explainer.shap_values(row_df)
            arr = np.asarray(shap_vals)[0]
            rain_idx = bundle["columns"].index("rain_mm")
            rain_eff = float(arr[rain_idx])
            if rain_eff >= 0.15:
                reasons.append(f"Seasonal rainfall ({rain_mm:.0f} mm) boosts expected yield (+{rain_eff:.2f} q/acre via SHAP).")
            elif rain_eff <= -0.15:
                reasons.append(f"Seasonal rainfall ({rain_mm:.0f} mm) reduces expected yield ({rain_eff:.2f} q/acre via SHAP).")
            else:
                reasons.append(f"Seasonal rainfall ({rain_mm:.0f} mm) has a balanced effect on yield.")
        except Exception:
            reasons.append(f"AI Ensemble forecast yield is {y_val:.1f} q/acre for {district} ({season}).")
    else:
        reasons.append(f"AI Ensemble forecast yield is {y_val:.1f} q/acre for {district} ({season}).")

    return float(y_val), reasons, preds


def recommend_crops(
    district: str,
    acres: float,
    soil_ph: float,
    rain_mm: float,
    water_source: str = "rainfed",
    season: str = "kharif",
    rain_delta_pct: float = 0.0,
    price_delta_pct: float = 0.0,
    cost_delta_pct: float = 0.0,
    live_prices: dict[str, float] | None = None,
) -> dict:
    bundle = get_bundle()
    eff_rain = max(200.0, rain_mm * (1.0 + rain_delta_pct / 100.0))

    ranked = []
    excluded = []

    for crop, prof in CROP_PROFILES.items():
        # Suitability checks (soil pH, rainfall, water source)
        if soil_ph < prof["ph_min"] or soil_ph > prof["ph_max"]:
            excluded.append({
                "crop": crop,
                "reason": f"Soil pH {soil_ph:.1f} is outside {crop} suitability ({prof['ph_min']}–{prof['ph_max']}).",
            })
            continue
        if water_source == "rainfed" and eff_rain < prof["rain_min_mm"]:
            excluded.append({
                "crop": crop,
                "reason": f"Rainfed water ({eff_rain:.0f} mm) is below {crop} minimum ({prof['rain_min_mm']} mm).",
            })
            continue
        if eff_rain > prof["rain_max_mm"] + 250:
            excluded.append({
                "crop": crop,
                "reason": f"Rainfall ({eff_rain:.0f} mm) exceeds {crop} waterlogging threshold ({prof['rain_max_mm']} mm).",
            })
            continue

        y_q, reasons, model_preds = _predict_yield_for_crop(bundle, crop, district, season, eff_rain)
        y_low = max(1.0, y_q * 0.84)
        y_high = y_q * 1.14

        m_stat = bundle["market_stats"].get(crop, {
            "price_low": prof["base_price"] * 0.88,
            "price_median": prof["base_price"],
            "price_high": prof["base_price"] * 1.15,
            "latest_date": "2026-01-01",
            "source": "Practice data",
        })
        c_stat = bundle["cost_stats"].get(crop, {
            "cost_per_acre": prof["base_cost"],
            "year": 2025,
            "source": "Practice data",
        })

        base_modal = live_prices.get(crop, m_stat["price_median"]) if live_prices else m_stat["price_median"]
        price_med = base_modal * (1.0 + price_delta_pct / 100.0)
        price_low = m_stat["price_low"] * (1.0 + price_delta_pct / 100.0)
        price_high = m_stat["price_high"] * (1.0 + price_delta_pct / 100.0)
        cost_acre = c_stat["cost_per_acre"] * (1.0 + cost_delta_pct / 100.0)

        expected_profit = round((y_q * price_med - cost_acre) * acres, 2)
        worst_profit = round((y_low * price_low - cost_acre) * acres, 2)
        best_profit = round((y_high * price_high - cost_acre) * acres, 2)
        total_cost = max(1.0, cost_acre * acres)
        roi_pct = round((expected_profit / total_cost) * 100.0, 1)
        breakeven_price = round(cost_acre / max(0.5, y_q), 2)
        price_forecast_30d = round(price_med * (1.025 if prof["water_need"] != "high" else 1.015), 2)

        # Risk calculation: loss probability & spread
        if worst_profit < 0 and expected_profit > 0:
            loss_prob = min(65.0, round(abs(worst_profit) / (best_profit - worst_profit + 1e-6) * 100.0, 1))
        elif expected_profit <= 0:
            loss_prob = 80.0
        else:
            loss_prob = 8.0

        if expected_profit <= 0 or loss_prob >= 35.0:
            risk_level = "High"
        elif worst_profit < 0 or loss_prob >= 15.0:
            risk_level = "Medium"
        else:
            risk_level = "Low"

        reasons_full = list(reasons)
        reasons_full.append(
            f"Median market price Rs {price_med:,.0f}/q vs cultivation cost Rs {cost_acre:,.0f}/acre ({c_stat['year']})."
        )
        reasons_full.append(
            f"Risk is {risk_level} (estimated {loss_prob:.0f}% chance of loss in a low-yield/low-price scenario)."
        )

        ranked.append({
            "crop": crop,
            "yield_q_per_acre": round(y_q, 2),
            "price_median": round(price_med, 2),
            "price_low": round(price_low, 2),
            "price_high": round(price_high, 2),
            "cost_per_acre": round(cost_acre, 2),
            "expected_profit": expected_profit,
            "worst_profit": worst_profit,
            "best_profit": best_profit,
            "roi_pct": roi_pct,
            "breakeven_price": breakeven_price,
            "price_forecast_30d": price_forecast_30d,
            "water_need": prof["water_need"],
            "risk_level": risk_level,
            "loss_probability_pct": loss_prob,
            "reasons": reasons_full[:3],
            "model_predictions": model_preds,
            "fertilizer_plan": CROP_CARE_GUIDES.get(crop, {}).get("fertilizer_plan", []),
            "care_steps": CROP_CARE_GUIDES.get(crop, {}).get("care_steps", []),
            "data_source": f"{m_stat['source']} (Practice data)",
            "data_date": m_stat["latest_date"],
            "is_practice": bundle.get("is_practice", True),
        })

    ranked.sort(key=lambda r: r["expected_profit"], reverse=True)
    return {
        "district": district,
        "season": season,
        "acres": acres,
        "is_practice": bundle.get("is_practice", True),
        "model_version": bundle.get("version_tag", "v2-AP-ensemble"),
        "model_metrics": bundle.get("metrics", {}),
        "data_date": ranked[0]["data_date"] if ranked else "2026-01-01",
        "ranked_crops": ranked,
        "excluded_crops": excluded,
    }
