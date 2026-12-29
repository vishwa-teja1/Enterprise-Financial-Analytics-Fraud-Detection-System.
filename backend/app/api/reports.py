import os
import uuid
from datetime import datetime, timezone
import pandas as pd
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
from sqlalchemy import func
from sqlalchemy.orm import Session
from app.database.session import get_db
from app.models.transaction import Transaction
from app.models.system import GeneratedReport
from app.models.user import User
from app.api.deps import require_analyst_or_admin
from app.services.audit import log_audit_event

router = APIRouter(prefix="/api/reports", tags=["Reports"])

REPORTS_DIR = "generated_reports"
os.makedirs(REPORTS_DIR, exist_ok=True)


class ReportRequest(BaseModel):
    title: str = Field(default="EFAD Executive Fraud & Analytics Report")
    report_format: str = Field(default="PDF", pattern="^(PDF|CSV|Excel)$")


@router.post("/generate")
def generate_report(
    payload: ReportRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_analyst_or_admin),
):
    txns = db.query(Transaction).filter(Transaction.owner_id == current_user.id).order_by(Transaction.timestamp.desc()).all()
    total_count = len(txns)
    total_val = sum(t.amount for t in txns)
    high_risk = [t for t in txns if t.risk_classification == "High"]
    confirmed = [t for t in txns if t.is_confirmed_fraud == 1]

    file_id = uuid.uuid4().hex[:8]
    if payload.report_format == "CSV":
        path = os.path.join(REPORTS_DIR, f"efad_report_{file_id}.csv")
        rows = [
            {
                "transaction_id": t.transaction_id,
                "amount": t.amount,
                "type": t.transaction_type,
                "timestamp": t.timestamp.isoformat(),
                "location": t.location,
                "merchant_category": t.merchant_category,
                "risk_score": t.risk_score,
                "risk_classification": t.risk_classification,
                "confirmed_fraud": t.is_confirmed_fraud,
            }
            for t in txns
        ]
        pd.DataFrame(rows).to_csv(path, index=False)
    elif payload.report_format == "Excel":
        path = os.path.join(REPORTS_DIR, f"efad_report_{file_id}.xlsx")
        summary_df = pd.DataFrame([{
            "Total Transactions": total_count,
            "Total Value": round(total_val, 2),
            "High Risk Count": len(high_risk),
            "Confirmed Fraud": len(confirmed),
            "Generated At": datetime.now(timezone.utc).isoformat(),
        }])
        txns_df = pd.DataFrame([
            {
                "Transaction ID": t.transaction_id,
                "Amount": t.amount,
                "Type": t.transaction_type,
                "Location": t.location,
                "Merchant": t.merchant_category,
                "Risk Score": t.risk_score,
                "Classification": t.risk_classification,
            }
            for t in txns
        ])
        with pd.ExcelWriter(path, engine="openpyxl") as writer:
            summary_df.to_excel(writer, sheet_name="Executive Summary", index=False)
            txns_df.to_excel(writer, sheet_name="Transactions", index=False)
    else:
        path = os.path.join(REPORTS_DIR, f"efad_report_{file_id}.pdf")
        c = canvas.Canvas(path, pagesize=letter)
        c.setFont("Helvetica-Bold", 16)
        c.drawString(50, 750, payload.title)
        c.setFont("Helvetica", 10)
        c.drawString(50, 730, f"Generated: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')} by {current_user.full_name}")
        c.line(50, 720, 560, 720)

        c.setFont("Helvetica-Bold", 12)
        c.drawString(50, 695, "Executive Summary")
        c.setFont("Helvetica", 10)
        c.drawString(50, 675, f"Total Transactions: {total_count}")
        c.drawString(50, 660, f"Total Transaction Value: ${total_val:,.2f}")
        c.drawString(50, 645, f"High-Risk Flagged Transactions: {len(high_risk)}")
        c.drawString(50, 630, f"Confirmed Fraud Cases: {len(confirmed)}")

        c.setFont("Helvetica-Bold", 12)
        c.drawString(50, 595, "Top High-Risk Transactions")
        c.setFont("Helvetica", 9)
        y = 575
        for t in high_risk[:15]:
            c.drawString(50, y, f"{t.transaction_id} | ${t.amount:,.2f} | {t.location} | {t.merchant_category} | Risk: {t.risk_score}/100")
            y -= 15
            if y < 60:
                break
        c.save()

    report = GeneratedReport(
        title=payload.title,
        report_format=payload.report_format,
        file_path=path,
        generated_by=current_user.id,
    )
    db.add(report)
    db.commit()
    db.refresh(report)

    log_audit_event(
        db,
        action="REPORT_GENERATED",
        user_id=current_user.id,
        resource_type="report",
        resource_id=report.id,
        details=f"Generated {payload.report_format} report: {payload.title}",
    )
    return report


@router.get("")
def list_reports(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_analyst_or_admin),
):
    return db.query(GeneratedReport).filter(GeneratedReport.generated_by == current_user.id).order_by(GeneratedReport.generated_at.desc()).all()


@router.get("/{report_id}/download")
def download_report(
    report_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_analyst_or_admin),
):
    report = db.query(GeneratedReport).filter(
        GeneratedReport.id == report_id,
        GeneratedReport.generated_by == current_user.id,
    ).first()
    if not report or not os.path.exists(report.file_path):
        raise HTTPException(status_code=404, detail="Report file not found")
    return FileResponse(report.file_path, filename=os.path.basename(report.file_path))
