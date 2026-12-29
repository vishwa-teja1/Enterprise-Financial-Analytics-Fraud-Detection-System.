from datetime import datetime
from typing import Optional
from fastapi import APIRouter, Depends
from sqlalchemy import func
from sqlalchemy.orm import Session
from app.database.session import get_db
from app.models.transaction import Transaction, Customer
from app.models.user import User
from app.api.deps import require_analyst_or_admin

router = APIRouter(prefix="/api/analytics", tags=["Analytics"])


@router.get("/overview")
def get_overview(
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_analyst_or_admin),
):
    q = db.query(Transaction).filter(Transaction.owner_id == current_user.id)
    if start_date:
        q = q.filter(Transaction.timestamp >= start_date)
    if end_date:
        q = q.filter(Transaction.timestamp <= end_date)

    total_transactions = q.count()
    total_value = float(q.with_entities(func.coalesce(func.sum(Transaction.amount), 0.0)).scalar() or 0.0)
    avg_value = round(total_value / total_transactions, 2) if total_transactions > 0 else 0.0

    flagged_q = q.filter(Transaction.risk_classification.in_(["High", "Medium"]))
    flagged_transactions = flagged_q.count()
    suspicious_value = float(flagged_q.with_entities(func.coalesce(func.sum(Transaction.amount), 0.0)).scalar() or 0.0)

    high_risk_transactions = q.filter(Transaction.risk_classification == "High").count()
    confirmed_fraud_cases = q.filter(Transaction.is_confirmed_fraud == 1).count()
    fraud_detection_rate = round((flagged_transactions / total_transactions) * 100, 2) if total_transactions > 0 else 0.0

    return {
        "total_transactions": total_transactions,
        "total_transaction_value": round(total_value, 2),
        "flagged_transactions": flagged_transactions,
        "confirmed_fraud_cases": confirmed_fraud_cases,
        "total_suspicious_value": round(suspicious_value, 2),
        "fraud_detection_rate": fraud_detection_rate,
        "average_transaction_value": avg_value,
        "high_risk_transactions": high_risk_transactions,
    }


@router.get("/trends")
def get_trends(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_analyst_or_admin),
):
    txns = db.query(Transaction).filter(Transaction.owner_id == current_user.id).order_by(Transaction.timestamp.asc()).all()

    daily_map = {}
    type_map = {}
    location_map = {}
    merchant_map = {}

    for t in txns:
        day = t.timestamp.strftime("%Y-%m-%d")
        if day not in daily_map:
            daily_map[day] = {"date": day, "total": 0, "flagged": 0, "volume": 0.0}
        daily_map[day]["total"] += 1
        daily_map[day]["volume"] = round(daily_map[day]["volume"] + t.amount, 2)
        if t.risk_classification in ("High", "Medium"):
            daily_map[day]["flagged"] += 1

        # By type
        if t.transaction_type not in type_map:
            type_map[t.transaction_type] = {"type": t.transaction_type, "total": 0, "flagged": 0}
        type_map[t.transaction_type]["total"] += 1
        if t.risk_classification in ("High", "Medium"):
            type_map[t.transaction_type]["flagged"] += 1

        # By location
        if t.location not in location_map:
            location_map[t.location] = {"location": t.location, "total": 0, "flagged": 0}
        location_map[t.location]["total"] += 1
        if t.risk_classification in ("High", "Medium"):
            location_map[t.location]["flagged"] += 1

        # By merchant
        if t.merchant_category not in merchant_map:
            merchant_map[t.merchant_category] = {"category": t.merchant_category, "total": 0, "high_risk": 0}
        merchant_map[t.merchant_category]["total"] += 1
        if t.risk_classification == "High":
            merchant_map[t.merchant_category]["high_risk"] += 1

    return {
        "daily_trends": list(daily_map.values()),
        "by_type": list(type_map.values()),
        "by_location": sorted(location_map.values(), key=lambda x: x["flagged"], reverse=True)[:10],
        "by_merchant": sorted(merchant_map.values(), key=lambda x: x["high_risk"], reverse=True)[:10],
    }


@router.get("/risk-distribution")
def get_risk_distribution(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_analyst_or_admin),
):
    rows = (
        db.query(Transaction.risk_classification, func.count(Transaction.id))
        .filter(Transaction.owner_id == current_user.id)
        .group_by(Transaction.risk_classification)
        .all()
    )
    return [
        {"risk_level": r[0] or "Unscored", "count": r[1]}
        for r in rows
    ]


@router.get("/customer-behaviour")
def get_customer_behaviour(
    limit: int = 50,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_analyst_or_admin),
):
    customers = db.query(Customer).limit(limit).all()
    results = []
    for c in customers:
        txns = [t for t in c.transactions if t.owner_id == current_user.id]
        if not txns:
            continue
        amounts = [t.amount for t in txns]
        high_risk_cnt = sum(1 for t in txns if t.risk_classification == "High")
        locations = list({t.location for t in txns})
        merchants = list({t.merchant_category for t in txns})
        results.append({
            "customer_id": c.id,
            "customer_code": c.customer_code,
            "transaction_count": len(txns),
            "avg_amount": round(sum(amounts) / len(amounts), 2),
            "max_amount": round(max(amounts), 2),
            "total_spend": round(sum(amounts), 2),
            "high_risk_count": high_risk_cnt,
            "unique_locations": len(locations),
            "top_merchants": merchants[:3],
            "unusual_activity_flag": high_risk_cnt > 0 or len(locations) > 3,
        })
    results.sort(key=lambda x: x["high_risk_count"], reverse=True)
    return results
