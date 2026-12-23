-- MySQL 8.x Schema for AI Crop Profitability and Smart Advisory System
-- Engine: InnoDB, Charset: utf8mb4

CREATE TABLE IF NOT EXISTS users (
  id BIGINT AUTO_INCREMENT PRIMARY KEY,
  name VARCHAR(120) NOT NULL,
  phone VARCHAR(20) NOT NULL UNIQUE,
  password_hash VARCHAR(255) NOT NULL,
  role ENUM('farmer','agronomist','admin') NOT NULL DEFAULT 'farmer',
  language VARCHAR(8) NOT NULL DEFAULT 'en',
  is_active BOOLEAN NOT NULL DEFAULT TRUE,
  created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
  INDEX ix_users_role (role)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE IF NOT EXISTS consents (
  id BIGINT AUTO_INCREMENT PRIMARY KEY,
  user_id BIGINT NOT NULL,
  accepted BOOLEAN NOT NULL DEFAULT FALSE,
  version VARCHAR(20) NOT NULL DEFAULT '1.0',
  accepted_at DATETIME DEFAULT CURRENT_TIMESTAMP,
  INDEX ix_consents_user_id (user_id),
  CONSTRAINT fk_consents_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE IF NOT EXISTS farms (
  id BIGINT AUTO_INCREMENT PRIMARY KEY,
  farmer_id BIGINT NOT NULL,
  name VARCHAR(120) NOT NULL DEFAULT 'My Farm',
  state VARCHAR(60) NOT NULL DEFAULT 'Karnataka',
  district VARCHAR(80) NOT NULL,
  latitude DECIMAL(9,6) NULL,
  longitude DECIMAL(9,6) NULL,
  acres DECIMAL(8,2) NOT NULL,
  soil_ph DECIMAL(4,2) NOT NULL,
  water_source ENUM('rainfed','borewell','canal','drip') NOT NULL DEFAULT 'rainfed',
  season ENUM('kharif','rabi','summer') NOT NULL DEFAULT 'kharif',
  created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
  INDEX ix_farms_farmer_id (farmer_id),
  INDEX ix_farms_district (district),
  CONSTRAINT fk_farms_farmer FOREIGN KEY (farmer_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE IF NOT EXISTS crops (
  id INT AUTO_INCREMENT PRIMARY KEY,
  code VARCHAR(40) NOT NULL UNIQUE,
  name_en VARCHAR(80) NOT NULL,
  name_hi VARCHAR(80) NOT NULL,
  name_kn VARCHAR(80) NOT NULL,
  ph_min DECIMAL(4,2) NOT NULL,
  ph_max DECIMAL(4,2) NOT NULL,
  rain_min_mm INT NOT NULL,
  rain_max_mm INT NOT NULL,
  water_need VARCHAR(20) NOT NULL DEFAULT 'medium',
  source_note VARCHAR(255) NOT NULL DEFAULT 'Practice data'
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE IF NOT EXISTS market_prices (
  id BIGINT AUTO_INCREMENT PRIMARY KEY,
  crop VARCHAR(40) NOT NULL,
  district VARCHAR(80) NOT NULL,
  market VARCHAR(100) NOT NULL,
  variety VARCHAR(80) NOT NULL DEFAULT 'FAQ',
  price_date DATE NOT NULL,
  min_price DECIMAL(12,2) NOT NULL,
  modal_price DECIMAL(12,2) NOT NULL,
  max_price DECIMAL(12,2) NOT NULL,
  source VARCHAR(120) NOT NULL DEFAULT 'Synthetic Practice',
  is_practice BOOLEAN NOT NULL DEFAULT TRUE,
  UNIQUE KEY uq_market_price (crop, market, variety, price_date),
  INDEX ix_market_prices_crop_date (crop, price_date),
  INDEX ix_market_prices_district (district)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE IF NOT EXISTS yield_history (
  id BIGINT AUTO_INCREMENT PRIMARY KEY,
  crop VARCHAR(40) NOT NULL,
  district VARCHAR(80) NOT NULL,
  season VARCHAR(20) NOT NULL DEFAULT 'kharif',
  year INT NOT NULL,
  rain_mm DECIMAL(8,2) NOT NULL,
  yield_q_per_acre DECIMAL(8,2) NOT NULL,
  source VARCHAR(120) NOT NULL DEFAULT 'Synthetic Practice',
  is_practice BOOLEAN NOT NULL DEFAULT TRUE,
  UNIQUE KEY uq_yield_history (crop, district, season, year),
  INDEX ix_yield_crop_district (crop, district)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE IF NOT EXISTS cultivation_costs (
  id BIGINT AUTO_INCREMENT PRIMARY KEY,
  crop VARCHAR(40) NOT NULL,
  state VARCHAR(60) NOT NULL DEFAULT 'Karnataka',
  year INT NOT NULL,
  cost_per_acre DECIMAL(12,2) NOT NULL,
  source VARCHAR(255) NOT NULL DEFAULT 'Synthetic Practice',
  is_practice BOOLEAN NOT NULL DEFAULT TRUE,
  UNIQUE KEY uq_cultivation_cost (crop, state, year)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE IF NOT EXISTS weather_cache (
  id BIGINT AUTO_INCREMENT PRIMARY KEY,
  district VARCHAR(80) NOT NULL,
  forecast_date DATE NOT NULL,
  temp_c DECIMAL(5,2) NOT NULL,
  rain_mm DECIMAL(7,2) NOT NULL,
  humidity_pct INT NOT NULL DEFAULT 60,
  wind_kmh DECIMAL(6,2) NOT NULL DEFAULT 10.00,
  payload_json JSON NULL,
  fetched_at DATETIME DEFAULT CURRENT_TIMESTAMP,
  UNIQUE KEY uq_weather_district_date (district, forecast_date)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE IF NOT EXISTS predictions (
  id BIGINT AUTO_INCREMENT PRIMARY KEY,
  farm_id BIGINT NULL,
  user_id BIGINT NOT NULL,
  district VARCHAR(80) NOT NULL,
  top_crop VARCHAR(40) NOT NULL,
  expected_profit DECIMAL(12,2) NOT NULL,
  worst_profit DECIMAL(12,2) NOT NULL,
  best_profit DECIMAL(12,2) NOT NULL,
  risk_level VARCHAR(16) NOT NULL,
  inputs_json JSON NOT NULL,
  results_json JSON NOT NULL,
  model_version VARCHAR(60) NOT NULL,
  data_date DATE NOT NULL,
  is_practice BOOLEAN NOT NULL DEFAULT TRUE,
  created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
  INDEX ix_predictions_user (user_id),
  CONSTRAINT fk_predictions_farm FOREIGN KEY (farm_id) REFERENCES farms(id) ON DELETE SET NULL,
  CONSTRAINT fk_predictions_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE IF NOT EXISTS disease_cases (
  id BIGINT AUTO_INCREMENT PRIMARY KEY,
  user_id BIGINT NOT NULL,
  crop VARCHAR(40) NOT NULL,
  image_path VARCHAR(255) NOT NULL,
  predicted_label VARCHAR(100) NOT NULL,
  confidence DECIMAL(5,4) NOT NULL,
  status ENUM('auto_resolved','pending_expert','expert_replied') NOT NULL DEFAULT 'pending_expert',
  quality_ok BOOLEAN NOT NULL DEFAULT TRUE,
  quality_notes VARCHAR(255) NULL,
  expert_id BIGINT NULL,
  expert_diagnosis VARCHAR(120) NULL,
  expert_reply TEXT NULL,
  created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
  replied_at DATETIME NULL,
  INDEX ix_disease_user (user_id),
  INDEX ix_disease_status (status),
  CONSTRAINT fk_disease_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
  CONSTRAINT fk_disease_expert FOREIGN KEY (expert_id) REFERENCES users(id) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE IF NOT EXISTS advisory_notes (
  id BIGINT AUTO_INCREMENT PRIMARY KEY,
  crop VARCHAR(40) NOT NULL,
  topic VARCHAR(120) NOT NULL,
  language VARCHAR(8) NOT NULL DEFAULT 'en',
  content TEXT NOT NULL,
  source_name VARCHAR(180) NOT NULL,
  source_page VARCHAR(40) NULL,
  approved BOOLEAN NOT NULL DEFAULT FALSE,
  approved_by BIGINT NULL,
  created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
  INDEX ix_advisory_crop_lang (crop, language, approved),
  CONSTRAINT fk_advisory_approver FOREIGN KEY (approved_by) REFERENCES users(id) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE IF NOT EXISTS questions (
  id BIGINT AUTO_INCREMENT PRIMARY KEY,
  user_id BIGINT NOT NULL,
  language VARCHAR(8) NOT NULL DEFAULT 'en',
  question_text TEXT NOT NULL,
  answer_text TEXT NULL,
  source_citation VARCHAR(255) NULL,
  escalated BOOLEAN NOT NULL DEFAULT FALSE,
  expert_reply TEXT NULL,
  created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
  INDEX ix_questions_user (user_id),
  INDEX ix_questions_escalated (escalated),
  CONSTRAINT fk_questions_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE IF NOT EXISTS feedback (
  id BIGINT AUTO_INCREMENT PRIMARY KEY,
  prediction_id BIGINT NOT NULL,
  user_id BIGINT NOT NULL,
  rating INT NOT NULL,
  actual_yield_q DECIMAL(8,2) NULL,
  comment TEXT NULL,
  created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT fk_feedback_pred FOREIGN KEY (prediction_id) REFERENCES predictions(id) ON DELETE CASCADE,
  CONSTRAINT fk_feedback_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE IF NOT EXISTS notifications (
  id BIGINT AUTO_INCREMENT PRIMARY KEY,
  user_id BIGINT NOT NULL,
  kind VARCHAR(40) NOT NULL DEFAULT 'info',
  title VARCHAR(160) NOT NULL,
  message TEXT NOT NULL,
  is_read BOOLEAN NOT NULL DEFAULT FALSE,
  created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
  INDEX ix_notifications_user_read (user_id, is_read),
  CONSTRAINT fk_notifications_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE IF NOT EXISTS model_versions (
  id BIGINT AUTO_INCREMENT PRIMARY KEY,
  version_tag VARCHAR(60) NOT NULL UNIQUE,
  model_type VARCHAR(60) NOT NULL,
  mae DECIMAL(8,4) NOT NULL,
  rmse DECIMAL(8,4) NOT NULL,
  baseline_mae DECIMAL(8,4) NOT NULL,
  is_active BOOLEAN NOT NULL DEFAULT FALSE,
  is_practice BOOLEAN NOT NULL DEFAULT TRUE,
  created_at DATETIME DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE IF NOT EXISTS audit_log (
  id BIGINT AUTO_INCREMENT PRIMARY KEY,
  user_id BIGINT NULL,
  action VARCHAR(80) NOT NULL,
  details_json JSON NULL,
  created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
  INDEX ix_audit_action (action),
  CONSTRAINT fk_audit_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
