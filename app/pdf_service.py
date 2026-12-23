"""Branded PDF advisory report generator and Gmail SMTP PDF attachment sender."""
from datetime import datetime, timezone
from email.mime.application import MIMEApplication
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
import smtplib
from fpdf import FPDF
from fpdf.enums import XPos, YPos
from app.config import get_settings

settings = get_settings()


def _safe_ascii(text: str) -> str:
    return (
        str(text)
        .replace("–", "-")
        .replace("—", "-")
        .replace("₹", "Rs ")
        .encode("latin-1", "replace")
        .decode("latin-1")
    )


def generate_advisory_pdf(rec_data: dict, farmer_name: str = "Farmer") -> bytes:
    """Build a clean, farmer-friendly PDF report with profit, risk, fertilizer & care plan."""
    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=14)
    pdf.add_page()

    # Header banner
    pdf.set_fill_color(6, 95, 70)
    pdf.rect(0, 0, 210, 28, style="F")
    pdf.set_text_color(255, 255, 255)
    pdf.set_font("Helvetica", "B", 16)
    pdf.set_y(7)
    pdf.cell(0, 8, "KrishiProfit AI - Andhra Pradesh Crop Advisory Report", new_x=XPos.LMARGIN, new_y=YPos.NEXT, align="C")
    pdf.set_font("Helvetica", "", 9)
    pdf.cell(
        0,
        5,
        _safe_ascii(f"Prepared for: {farmer_name} | Date: {datetime.now(timezone.utc).strftime('%d %b %Y %H:%M UTC')} | Practice Data"),
        new_x=XPos.LMARGIN,
        new_y=YPos.NEXT,
        align="C",
    )

    pdf.ln(10)
    pdf.set_text_color(30, 41, 59)
    pdf.set_font("Helvetica", "B", 11)
    pdf.cell(
        0,
        7,
        _safe_ascii(f"District: {rec_data.get('district')} | Season: {rec_data.get('season', '').title()} | Land: {rec_data.get('acres')} Acres"),
        new_x=XPos.LMARGIN,
        new_y=YPos.NEXT,
    )
    pdf.ln(2)

    for idx, c in enumerate(rec_data.get("ranked_crops", []), start=1):
        pdf.set_x(10)
        pdf.set_fill_color(236, 253, 245)
        pdf.set_font("Helvetica", "B", 11)
        pdf.cell(
            0,
            8,
            _safe_ascii(f"#{idx} {c['crop'].upper()} | Expected Profit: Rs {c['expected_profit']:,.0f} | Risk: {c['risk_level']}"),
            new_x=XPos.LMARGIN,
            new_y=YPos.NEXT,
            fill=True,
        )
        pdf.set_font("Helvetica", "", 9)
        pdf.cell(
            0,
            6,
            _safe_ascii(f"Yield: {c['yield_q_per_acre']} q/ac | Worst: Rs {c['worst_profit']:,.0f} | Best: Rs {c['best_profit']:,.0f} | ROI: {c.get('roi_pct', 0)}%"),
            new_x=XPos.LMARGIN,
            new_y=YPos.NEXT,
        )
        for r in c.get("reasons", []):
            pdf.set_x(10)
            pdf.multi_cell(190, 5, _safe_ascii(f"  - {r}"), new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        if c.get("fertilizer_plan"):
            pdf.set_x(10)
            pdf.set_font("Helvetica", "B", 9)
            pdf.cell(0, 5, "  Fertilizer Plan:", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
            pdf.set_font("Helvetica", "", 9)
            for f in c["fertilizer_plan"]:
                pdf.set_x(10)
                pdf.multi_cell(190, 5, _safe_ascii(f"    * {f}"), new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        if c.get("care_steps"):
            pdf.set_x(10)
            pdf.set_font("Helvetica", "B", 9)
            pdf.cell(0, 5, "  How to Take Care:", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
            pdf.set_font("Helvetica", "", 9)
            for s in c["care_steps"]:
                pdf.set_x(10)
                pdf.multi_cell(190, 5, _safe_ascii(f"    * {s}"), new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        pdf.ln(3)

    pdf.set_x(10)
    pdf.set_font("Helvetica", "I", 8)
    pdf.set_text_color(100, 116, 139)
    pdf.multi_cell(190, 5, "Note: Generated from KrishiProfit AI (Author: H. Kousar). Verify doses with local Rythu Bharosa Kendra (RBK).", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    return bytes(pdf.output())


def send_pdf_report_email(to_email: str, farmer_name: str, district: str, pdf_bytes: bytes) -> tuple[bool, str]:
    smtp_user = settings.SMTP_USER.strip()
    smtp_pass = settings.SMTP_APP_PASSWORD.replace(" ", "").strip()
    if not smtp_user or not smtp_pass or not to_email:
        return False, "SMTP credentials not configured on server"

    msg = MIMEMultipart()
    msg["Subject"] = f"KrishiProfit AI Crop Advisory PDF Report — {district}"
    msg["From"] = f"KrishiProfit AI <{smtp_user}>"
    msg["To"] = to_email

    html = f"""
    <div style="font-family:Arial,sans-serif;max-width:540px;margin:auto;border:1px solid #e2e8f0;border-radius:14px;overflow:hidden;">
      <div style="background:linear-gradient(135deg,#064e3b,#0f766e);color:#fff;padding:20px;text-align:center;">
        <h2 style="margin:0;">🌾 KrishiProfit AI — Andhra Pradesh</h2>
        <p style="margin:4px 0 0;font-size:12px;color:#a7f3d0;">Your Personalized Crop Profit, Fertilizer & Care PDF</p>
      </div>
      <div style="padding:20px;color:#1e293b;font-size:14px;">
        <p>Hello <b>{farmer_name}</b>,</p>
        <p>Attached is your real-time crop profitability, risk, fertilizer schedule, and care guide PDF for <b>{district}</b>.</p>
        <p style="font-size:12px;color:#64748b;">Built by H. Kousar • KrishiProfit AI</p>
      </div>
    </div>"""
    msg.attach(MIMEText(html, "html"))

    part = MIMEApplication(pdf_bytes, Name=f"KrishiProfit_{district}_Report.pdf")
    part["Content-Disposition"] = f'attachment; filename="KrishiProfit_{district}_Report.pdf"'
    msg.attach(part)

    try:
        with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT, timeout=15) as server:
            server.starttls()
            server.login(smtp_user, smtp_pass)
            server.sendmail(smtp_user, [to_email], msg.as_string())
        return True, "PDF report emailed successfully!"
    except Exception as exc:
        return False, str(exc)
