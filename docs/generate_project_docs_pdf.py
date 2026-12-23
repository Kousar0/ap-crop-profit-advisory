"""Generate crisp architecture & flowchart diagrams and compile the full Project Documentation PDF."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
from fpdf import FPDF
from fpdf.enums import XPos, YPos

DOCS_DIR = Path("docs")
IMG_DIR = DOCS_DIR / "diagrams"
IMG_DIR.mkdir(parents=True, exist_ok=True)


def _font(size: int = 16):
    try:
        return ImageFont.truetype("C:/Windows/Fonts/arial.ttf", size)
    except Exception:
        return ImageFont.load_default()


def _bold_font(size: int = 16):
    try:
        return ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", size)
    except Exception:
        return ImageFont.load_default()


def _draw_box(draw, xy, title, subtitle="", fill=(236, 253, 245), outline=(6, 95, 70), title_color=(6, 78, 59)):
    x1, y1, x2, y2 = xy
    draw.rounded_rectangle(xy, radius=14, fill=fill, outline=outline, width=3)
    f_title = _bold_font(17)
    f_sub = _font(13)
    cx = (x1 + x2) // 2
    if subtitle:
        draw.text((cx, y1 + 18), title, fill=title_color, font=f_title, anchor="mm")
        draw.text((cx, y1 + 42), subtitle, fill=(51, 65, 85), font=f_sub, anchor="mm")
    else:
        draw.text((cx, (y1 + y2) // 2), title, fill=title_color, font=f_title, anchor="mm")


def _draw_arrow(draw, x1, y1, x2, y2, color=(15, 118, 110)):
    draw.line([(x1, y1), (x2, y2)], fill=color, width=3)
    # simple arrowhead
    if y2 > y1 and abs(x2 - x1) < 10:
        draw.polygon([(x2, y2), (x2 - 7, y2 - 12), (x2 + 7, y2 - 12)], fill=color)
    elif x2 > x1 and abs(y2 - y1) < 10:
        draw.polygon([(x2, y2), (x2 - 12, y2 - 7), (x2 - 12, y2 + 7)], fill=color)


def make_architecture_diagram() -> Path:
    img = Image.new("RGB", (1000, 620), (248, 250, 252))
    d = ImageDraw.Draw(img)
    d.text((500, 26), "KrishiProfit AI — System Architecture", fill=(6, 78, 59), font=_bold_font(22), anchor="mm")

    _draw_box(d, (160, 55, 840, 115), "Users: Farmers (Selfie) | Agronomists (OTP) | Admin (OTP)", "English, Telugu, Hindi, Kannada", fill=(254, 249, 195), outline=(161, 98, 7), title_color=(113, 63, 18))
    _draw_arrow(d, 500, 115, 500, 145)

    _draw_box(d, (120, 145, 880, 210), "Presentation Layer: React + Vite + Tailwind + Leaflet Map", "Welcome Page, 26 AP Districts Map, Live Sparklines, What-If Sliders, PDF & Voice", fill=(224, 242, 254), outline=(3, 105, 161), title_color=(12, 74, 110))
    _draw_arrow(d, 500, 210, 500, 245)

    _draw_box(d, (120, 245, 880, 315), "API & Real-Time Layer: FastAPI + JWT + WebSockets", "/auth (Selfie/OTP), /recommend, /what-if, /disease/screen, /report/email-pdf, /ws/*", fill=(236, 253, 245), outline=(6, 95, 70))
    _draw_arrow(d, 500, 315, 500, 350)

    _draw_box(d, (60, 350, 480, 435), "5-Model AI Ensemble + SHAP", "LightGBM, Random Forest, GBR, Extra Trees, Ridge", fill=(238, 242, 255), outline=(67, 56, 202), title_color=(49, 46, 129))
    _draw_box(d, (520, 350, 940, 435), "Leaf Health, PDF & Gmail SMTP", "Pillow Quality Check, fpdf2 Report, Branded HTML OTP", fill=(255, 241, 242), outline=(190, 18, 60), title_color=(136, 19, 55))
    _draw_arrow(d, 270, 435, 270, 475)
    _draw_arrow(d, 730, 435, 730, 475)

    _draw_box(d, (60, 475, 480, 545), "Database: SQLAlchemy (MySQL 8 / SQLite)", "Users, Farms, Predictions, Cases, Notes, Audit", fill=(241, 245, 249), outline=(71, 85, 105), title_color=(30, 41, 59))
    _draw_box(d, (520, 475, 940, 545), "Live External APIs", "Open-Meteo Weather, Sunrise-Sunset, AP Schemes", fill=(240, 253, 250), outline=(13, 148, 136), title_color=(17, 94, 89))

    d.text((500, 585), "Hosted on Docker + Render Cloud (HTTPS + WebSockets)", fill=(100, 116, 139), font=_bold_font(15), anchor="mm")
    out = IMG_DIR / "architecture.png"
    img.save(out)
    return out


def make_ai_flowchart() -> Path:
    img = Image.new("RGB", (1000, 520), (248, 250, 252))
    d = ImageDraw.Draw(img)
    d.text((500, 26), "Crop Recommendation & 5-Model AI Ensemble Flowchart", fill=(6, 78, 59), font=_bold_font(22), anchor="mm")

    _draw_box(d, (60, 75, 310, 150), "1. Farmer Input", "AP District, Acres, Soil pH, Rain")
    _draw_arrow(d, 310, 112, 370, 112)
    _draw_box(d, (370, 75, 630, 150), "2. Live Weather & Rules", "Open-Meteo + Filter Unsuitable")
    _draw_arrow(d, 630, 112, 690, 112)
    _draw_box(d, (690, 75, 940, 150), "3. 5-Model AI Predict", "LGBM + RF + GBR + ET + Ridge")

    _draw_arrow(d, 815, 150, 815, 210)
    _draw_box(d, (690, 210, 940, 290), "4. Weighted Ensemble", "Combines top models by 1/MAE")
    _draw_arrow(d, 690, 250, 630, 250)
    _draw_box(d, (370, 210, 630, 290), "5. Profit & Risk Engine", "Worst / Expected / Best + ROI%")
    _draw_arrow(d, 370, 250, 310, 250)
    _draw_box(d, (60, 210, 310, 290), "6. SHAP + Care Guide", "Reasons, Fertilizer & Care Plan")

    _draw_arrow(d, 185, 290, 185, 355)
    _draw_box(d, (120, 355, 880, 445), "7. Interactive Outputs: What-If Sliders + PDF Download / Email + Voice Read-Aloud", "Recalculates live as farmer adjusts Rainfall, Market Price, or Input Cost", fill=(238, 242, 255), outline=(67, 56, 202), title_color=(49, 46, 129))

    out = IMG_DIR / "ai_flowchart.png"
    img.save(out)
    return out


def make_auth_and_realtime_flowchart() -> Path:
    img = Image.new("RGB", (1000, 520), (248, 250, 252))
    d = ImageDraw.Draw(img)
    d.text((500, 26), "Role-Based Security (Selfie / Email OTP) & Real-Time Flow", fill=(6, 78, 59), font=_bold_font(21), anchor="mm")

    _draw_box(d, (50, 75, 470, 145), "Farmer Registration & Login", "Selfie Photo Required (Quality Checked) | No OTP", fill=(236, 253, 245), outline=(6, 95, 70))
    _draw_box(d, (530, 75, 950, 145), "Admin & Agronomist Auth", "6-Digit Gmail OTP (Branded HTML Cover & Logo)", fill=(255, 241, 242), outline=(190, 18, 60), title_color=(136, 19, 55))

    _draw_arrow(d, 260, 145, 260, 200)
    _draw_arrow(d, 740, 145, 740, 200)

    _draw_box(d, (50, 200, 470, 285), "Farmer Uploads Leaf Photo / Question", "Low confidence or unknown -> Escalated via WebSocket")
    _draw_box(d, (530, 200, 950, 285), "Agronomist Queue & Admin Console", "Live Queue Updates, Approve Notes, Broadcast Alerts")

    _draw_arrow(d, 530, 242, 470, 242)
    _draw_arrow(d, 260, 285, 260, 345)
    _draw_arrow(d, 740, 285, 740, 345)

    _draw_box(d, (80, 345, 920, 445), "Real-Time WebSocket Hub (/ws/market, /ws/expert-queue, /ws/notifications)", "4s Mandi Price Sparklines • Instant Expert Replies • Live Admin Broadcast Alerts", fill=(224, 242, 254), outline=(3, 105, 161), title_color=(12, 74, 110))

    out = IMG_DIR / "auth_realtime_flowchart.png"
    img.save(out)
    return out


def build_pdf():
    arch_img = make_architecture_diagram()
    ai_img = make_ai_flowchart()
    auth_img = make_auth_and_realtime_flowchart()

    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=15)

    def section_title(title: str):
        pdf.set_x(10)
        pdf.set_fill_color(236, 253, 245)
        pdf.set_text_color(6, 78, 59)
        pdf.set_font("Helvetica", "B", 13)
        pdf.cell(0, 9, title, new_x=XPos.LMARGIN, new_y=YPos.NEXT, fill=True)
        pdf.ln(2)
        pdf.set_text_color(30, 41, 59)

    def body_text(text: str):
        pdf.set_x(10)
        pdf.set_font("Helvetica", "", 10)
        pdf.multi_cell(190, 5.5, text, new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        pdf.ln(1.5)

    def bullet(title: str, desc: str):
        pdf.set_x(12)
        pdf.set_font("Helvetica", "B", 10)
        pdf.write(5.5, f"- {title}: ")
        pdf.set_font("Helvetica", "", 10)
        pdf.multi_cell(185, 5.5, desc, new_x=XPos.LMARGIN, new_y=YPos.NEXT)

    # PAGE 1: COVER & ABSTRACT
    pdf.add_page()
    pdf.set_fill_color(6, 78, 59)
    pdf.rect(0, 0, 210, 52, style="F")
    pdf.set_text_color(255, 255, 255)
    pdf.set_y(12)
    pdf.set_font("Helvetica", "B", 20)
    pdf.cell(0, 10, "KrishiProfit AI", new_x=XPos.LMARGIN, new_y=YPos.NEXT, align="C")
    pdf.set_font("Helvetica", "B", 12)
    pdf.cell(0, 7, "Andhra Pradesh Crop Profitability & Real-Time Smart Advisory System", new_x=XPos.LMARGIN, new_y=YPos.NEXT, align="C")
    pdf.set_font("Helvetica", "", 10)
    pdf.cell(0, 6, "Author: H. Kousar  |  Live App: https://crop-profit-advisory-ai.onrender.com", new_x=XPos.LMARGIN, new_y=YPos.NEXT, align="C")

    pdf.set_y(60)
    section_title("1. Project Abstract")
    body_text(
        "Farmers often choose crops based only on expected yield or habit, without knowing whether market prices, "
        "rainfall changes, or input costs will leave them with a profit or a loss. KrishiProfit AI is a full-stack, "
        "real-time agricultural decision support web application built for all 26 districts of Andhra Pradesh "
        "(covering Paddy, Cotton, Maize, Groundnut, and Chilli). The farmer enters land size, soil pH, water source, "
        "and season. The system filters unsuitable crops, runs a 5-Model AI Ensemble (LightGBM, Random Forest, Gradient "
        "Boosting, Extra Trees, and Ridge Regression) to predict yield, calculates Worst / Expected / Best profit after "
        "costs, explains why using SHAP values, and provides stage-wise fertilizer schedules and crop care guides."
    )
    body_text(
        "To make the platform practical for everyday farmers, it includes a live WebSocket market price ticker, "
        "real-time Open-Meteo weather and solar spraying-window alerts, a What-If simulator, leaf photo health screening "
        "with automatic escalation to human Agronomists, multilingual support (English, Telugu, Hindi, Kannada) with "
        "voice read-aloud, 1-click PDF report download and email delivery, and role-based security (Farmer Selfie "
        "verification + Admin/Agronomist Gmail OTP)."
    )

    section_title("2. Why This Project Is Needed (Simple Explanation)")
    bullet("Profit Over Yield", "A high-yield crop can still cause a loss if cultivation costs are high or mandi prices drop.")
    bullet("Risk Before Sowing", "Shows Worst, Expected, and Best profit plus loss probability (%) before buying seeds.")
    bullet("Real-Time Decisions", "Live weather forecasts and mandi price streams keep advice current, not static.")
    bullet("Easy For Every Farmer", "Simple language, Telugu/Hindi/Kannada UI, voice read-aloud, fertilizer plans, and PDF reports.")
    bullet("Human Expert Safety Net", "Uncertain leaf photos and unanswerable questions are escalated to an Agronomist, never guessed.")

    # PAGE 2: TECH STACK & WHY EACH TOOL WAS USED
    pdf.add_page()
    section_title("3. Complete Technology Stack & Why Each Tool Was Used")
    stack_rows = [
        ("Backend API", "Python 3.12 + FastAPI + Pydantic", "Fast, type-safe REST APIs, automatic /docs Swagger UI, and native WebSockets."),
        ("AI / ML Yield Models", "LightGBM, Random Forest, Gradient Boosting, Extra Trees, Ridge", "Trains 5 diverse models, compares against District Baseline, and combines top models into a Weighted Ensemble."),
        ("AI Explainability", "SHAP (TreeExplainer)", "Explains in plain English how rainfall and farm inputs affect predicted yield."),
        ("Real-Time Engine", "FastAPI WebSockets + Open-Meteo + Sunrise-Sunset API", "Streams 4s mandi price ticks, live 7-day weather forecasts, and spraying windows."),
        ("Database & ORM", "SQLAlchemy 2.0 (MySQL 8.x & SQLite)", "Stores users, farms, predictions, disease cases, advisory notes, and audit logs."),
        ("Frontend UI", "React 18 + Vite + Tailwind CSS + Leaflet", "Fast responsive UI with interactive 26-district Andhra Pradesh map and SVG charts."),
        ("PDF & Email OTP", "fpdf2 + Gmail SMTP (STARTTLS)", "Generates downloadable PDF advisory reports and sends branded HTML 6-digit OTPs."),
        ("Deployment", "Docker + Render Cloud", "Packages backend + built frontend in one container with HTTPS and WebSocket support."),
    ]
    pdf.set_font("Helvetica", "B", 9)
    pdf.set_fill_color(241, 245, 249)
    pdf.cell(38, 7, "Layer", border=1, fill=True)
    pdf.cell(62, 7, "Technology Used", border=1, fill=True)
    pdf.cell(90, 7, "Why It Was Chosen", border=1, fill=True, new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    for layer, tech, why in stack_rows:
        pdf.set_font("Helvetica", "B", 8.5)
        x_start, y_start = pdf.get_x(), pdf.get_y()
        pdf.cell(38, 11, layer, border=1)
        pdf.set_font("Helvetica", "", 8.5)
        pdf.cell(62, 11, tech[:38], border=1)
        pdf.multi_cell(90, 5.5, why, border=1, new_x=XPos.LMARGIN, new_y=YPos.NEXT)

    pdf.ln(4)
    section_title("4. System Architecture Diagram")
    pdf.image(str(arch_img), x=10, w=190)

    # PAGE 3: AI FLOWCHART & AUTH/REALTIME FLOWCHART
    pdf.add_page()
    section_title("5. AI Prediction & What-If Flowchart")
    pdf.image(str(ai_img), x=10, w=190)
    pdf.ln(4)
    section_title("6. Role-Based Security & Real-Time WebSocket Flowchart")
    pdf.image(str(auth_img), x=10, w=190)

    # PAGE 4: KEY FEATURES, ML METRICS & VERIFICATION
    pdf.add_page()
    section_title("7. All Application Features (By User Role)")
    bullet("Farmer Features", "Selfie registration (no OTP), Profile & Saved Farms, 26-district AP Map, 5-Model AI Profit & Risk Ranking, What-If Sliders, Fertilizer & Care Guides, Leaf Photo Health Screening, Fertilizer/Seed/Water Calculator, CSV Upload, Multilingual UI + Voice, PDF Download & Email, and AP Welfare Schemes/Helplines.")
    bullet("Agronomist Features", "Email OTP registration & login, Real-time WebSocket queue for pending leaf cases and escalated questions, 1-click reply & farmer notification, and Verified Advisory Notes Manager.")
    bullet("Admin Features", "Email OTP registration & 2FA login, Retrain all 5 AI models, Activate/Rollback model versions, User Role Management, Audit Logs, and Live WebSocket Broadcast Alerts to all farmers.")

    pdf.ln(2)
    section_title("8. AI/ML Model Evaluation Results (Time-Based Split)")
    body_text(
        "Models were trained on historical data (<= 2023) and tested on future years (>= 2024) to prevent data leakage. "
        "Observed test metrics (quintals/acre):"
    )
    bullet("District Baseline", "MAE = 1.6408  |  RMSE = 2.2320")
    bullet("Ridge Regression", "MAE = 2.1951  |  RMSE = 2.8587")
    bullet("Extra Trees Regressor", "MAE = 1.0071  |  RMSE = 1.3885")
    bullet("Gradient Boosting", "MAE = 0.9957  |  RMSE = 1.3986")
    bullet("Random Forest", "MAE = 0.9932  |  RMSE = 1.3684")
    bullet("LightGBM", "MAE = 0.9471  |  RMSE = 1.3282")
    bullet("Weighted AI Ensemble", "MAE = 0.9643  |  RMSE = 1.3500 (beats baseline by ~41% lower error)")

    pdf.ln(2)
    section_title("9. Automated Testing & Deployment Verification")
    bullet("Pytest Suite", "7/7 automated backend tests passed (health, unit conversion, farmer isolation, AI recommend & what-if, disease & Q&A escalation, Admin-only OTP flow, Farmer selfie registration, PDF generation, and fertilizer calculator).")
    bullet("Production Build", "React + Vite production bundle built cleanly with 0 errors and deployed via Docker on Render.")
    bullet("Practice Data Notice", "Current crop yield, price, and cost tables use synthetic Andhra Pradesh practice data and are clearly labeled on every screen and report.")

    out_pdf = DOCS_DIR / "KrishiProfit_AI_Project_Documentation.pdf"
    pdf.output(str(out_pdf))
    print(f"Generated PDF: {out_pdf}")


if __name__ == "__main__":
    build_pdf()
