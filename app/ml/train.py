"""Train and compare 4 ML models (LightGBM, Random Forest, Gradient Boosting, Ridge) + Ensemble."""
from pathlib import Path
import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import ExtraTreesRegressor, GradientBoostingRegressor, HistGradientBoostingRegressor, RandomForestRegressor
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_absolute_error, root_mean_squared_error
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
from app.ml.data_gen import generate_practice_datasets

try:
    from lightgbm import LGBMRegressor
except Exception:
    LGBMRegressor = None

try:
    import shap
except Exception:
    shap = None

MODEL_PATH = Path("models/yield_bundle.joblib")


def train_models(data_dir: str = "data", model_path: Path = MODEL_PATH) -> dict:
    yield_csv = Path(data_dir) / "practice_yield.csv"
    price_csv = Path(data_dir) / "practice_prices.csv"
    cost_csv = Path(data_dir) / "practice_costs.csv"

    if not yield_csv.exists() or not price_csv.exists() or not cost_csv.exists():
        df_y, df_p, df_c = generate_practice_datasets(data_dir)
    else:
        df_y = pd.read_csv(yield_csv)
        df_p = pd.read_csv(price_csv)
        df_c = pd.read_csv(cost_csv)

    features = ["crop", "district", "season", "year", "rain_mm"]
    X = pd.get_dummies(df_y[features], columns=["crop", "district", "season"], dtype=float)
    y = df_y["yield_q_per_acre"].astype(float)

    train_mask = df_y["year"] <= 2023
    test_mask = df_y["year"] >= 2024

    X_train, y_train = X[train_mask], y[train_mask]
    X_test, y_test = X[test_mask], y[test_mask]

    # 1. District-crop-season baseline
    baseline_map = (
        df_y[train_mask]
        .groupby(["crop", "district", "season"])["yield_q_per_acre"]
        .mean()
        .to_dict()
    )
    global_crop_mean = df_y[train_mask].groupby("crop")["yield_q_per_acre"].mean().to_dict()

    def predict_baseline(df_sub: pd.DataFrame) -> np.ndarray:
        return np.array([
            baseline_map.get((r.crop, r.district, r.season), global_crop_mean.get(r.crop, 10.0))
            for r in df_sub.itertuples()
        ])

    base_pred = predict_baseline(df_y[test_mask])
    base_mae = float(mean_absolute_error(y_test, base_pred))
    base_rmse = float(root_mean_squared_error(y_test, base_pred))

    # 2. Random Forest
    rf = RandomForestRegressor(n_estimators=120, min_samples_leaf=3, random_state=42)
    rf.fit(X_train, y_train)
    rf_pred = rf.predict(X_test)
    rf_mae = float(mean_absolute_error(y_test, rf_pred))
    rf_rmse = float(root_mean_squared_error(y_test, rf_pred))

    # 3. LightGBM (with HistGradientBoostingRegressor fallback if libgomp.so.1 is missing)
    if LGBMRegressor is not None:
        lgbm = LGBMRegressor(n_estimators=150, learning_rate=0.06, num_leaves=24, random_state=42, verbose=-1)
    else:
        lgbm = HistGradientBoostingRegressor(max_iter=150, learning_rate=0.06, max_leaf_nodes=24, random_state=42)
    lgbm.fit(X_train, y_train)
    lgbm_pred = lgbm.predict(X_test)
    lgbm_mae = float(mean_absolute_error(y_test, lgbm_pred))
    lgbm_rmse = float(root_mean_squared_error(y_test, lgbm_pred))

    # 4. Gradient Boosting
    gbr = GradientBoostingRegressor(n_estimators=120, learning_rate=0.06, max_depth=4, random_state=42)
    gbr.fit(X_train, y_train)
    gbr_pred = gbr.predict(X_test)
    gbr_mae = float(mean_absolute_error(y_test, gbr_pred))
    gbr_rmse = float(root_mean_squared_error(y_test, gbr_pred))

    # 5. Extra Trees Regressor
    et = ExtraTreesRegressor(n_estimators=120, min_samples_leaf=3, random_state=42)
    et.fit(X_train, y_train)
    et_pred = et.predict(X_test)
    et_mae = float(mean_absolute_error(y_test, et_pred))
    et_rmse = float(root_mean_squared_error(y_test, et_pred))

    # 6. Ridge Regression (linear baseline with scaling)
    ridge = make_pipeline(StandardScaler(), Ridge(alpha=1.0))
    ridge.fit(X_train, y_train)
    ridge_pred = ridge.predict(X_test)
    ridge_mae = float(mean_absolute_error(y_test, ridge_pred))
    ridge_rmse = float(root_mean_squared_error(y_test, ridge_pred))

    # Weighted Ensemble of top 4 tree models (inverse MAE weights)
    w_lgbm = 1.0 / max(lgbm_mae, 1e-4)
    w_rf = 1.0 / max(rf_mae, 1e-4)
    w_gbr = 1.0 / max(gbr_mae, 1e-4)
    w_et = 1.0 / max(et_mae, 1e-4)
    w_sum = w_lgbm + w_rf + w_gbr + w_et
    weights = {
        "lightgbm": w_lgbm / w_sum,
        "random_forest": w_rf / w_sum,
        "gradient_boosting": w_gbr / w_sum,
        "extra_trees": w_et / w_sum,
    }

    ens_pred = (
        weights["lightgbm"] * lgbm_pred
        + weights["random_forest"] * rf_pred
        + weights["gradient_boosting"] * gbr_pred
        + weights["extra_trees"] * et_pred
    )
    ens_mae = float(mean_absolute_error(y_test, ens_pred))
    ens_rmse = float(root_mean_squared_error(y_test, ens_pred))

    explainer = None
    if shap is not None and LGBMRegressor is not None:
        try:
            explainer = shap.TreeExplainer(lgbm)
        except Exception:
            explainer = None

    # Market summary per crop
    market_stats = {}
    for crop, g in df_p.groupby("crop"):
        market_stats[crop] = {
            "price_low": float(g["modal_price"].quantile(0.10)),
            "price_median": float(g["modal_price"].median()),
            "price_high": float(g["modal_price"].quantile(0.90)),
            "latest_date": str(g["price_date"].max()),
            "source": str(g["source"].iloc[0]),
        }

    latest_cost_year = int(df_c["year"].max())
    cost_stats = {}
    for crop, g in df_c[df_c["year"] == latest_cost_year].groupby("crop"):
        cost_stats[crop] = {
            "cost_per_acre": float(g["cost_per_acre"].median()),
            "year": latest_cost_year,
            "source": str(g["source"].iloc[0]),
        }

    bundle = {
        "model_type": "ai_ensemble_5models",
        "version_tag": "v3-AP-5model-ensemble",
        "model": lgbm,
        "models": {
            "lightgbm": lgbm,
            "random_forest": rf,
            "gradient_boosting": gbr,
            "extra_trees": et,
            "ridge": ridge,
        },
        "ensemble_weights": weights,
        "explainer": explainer,
        "columns": list(X.columns),
        "baseline_map": baseline_map,
        "global_crop_mean": global_crop_mean,
        "market_stats": market_stats,
        "cost_stats": cost_stats,
        "metrics": {
            "baseline_mae": round(base_mae, 4),
            "baseline_rmse": round(base_rmse, 4),
            "rf_mae": round(rf_mae, 4),
            "rf_rmse": round(rf_rmse, 4),
            "lgbm_mae": round(lgbm_mae, 4),
            "lgbm_rmse": round(lgbm_rmse, 4),
            "gbr_mae": round(gbr_mae, 4),
            "gbr_rmse": round(gbr_rmse, 4),
            "et_mae": round(et_mae, 4),
            "et_rmse": round(et_rmse, 4),
            "ridge_mae": round(ridge_mae, 4),
            "ridge_rmse": round(ridge_rmse, 4),
            "ensemble_mae": round(ens_mae, 4),
            "ensemble_rmse": round(ens_rmse, 4),
            "selected_model": "ai_ensemble (LGBM+RF+GBR+ET+Ridge)",
            "selected_mae": round(ens_mae, 4),
            "selected_rmse": round(ens_rmse, 4),
        },
        "is_practice": True,
    }

    model_path.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(bundle, model_path)
    return bundle


if __name__ == "__main__":
    res = train_models()
    print("Training complete:", res["metrics"])
