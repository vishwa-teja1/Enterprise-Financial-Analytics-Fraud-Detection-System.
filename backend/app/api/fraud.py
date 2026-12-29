from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import desc
from sqlalchemy.orm import Session
from app.database.session import get_db
from app.models.transaction import Transaction
from app.models.fraud import FraudPrediction, Investigation, ModelVersion
from app.models.user import User
from app.api.deps import require_analyst_or_admin
from app.services.ml_predictor import predictor_service
from app.services.audit import log_audit_event

router = APIRouter(prefix="/api/fraud", tags=["Fraud Detection & XAI"])


def _score_and_store(txn: Transaction, db: Session) -> FraudPrediction:
    result = predictor_service.predict_transaction({
        "amount": txn.amount,
        "transaction_type": txn.transaction_type,
        "timestamp": txn.timestamp,
        "merchant_category": txn.merchant_category,
        "payment_method": txn.payment_method,
    })

    txn.fraud_probability = result["fraud_probability"]
    txn.risk_score = result["risk_score"]
    txn.risk_classification = result["risk_classification"]

    model_ver = db.query(ModelVersion).filter(ModelVersion.model_name == result["model_identifier"]).first()

    pred = FraudPrediction(
        transaction_id=txn.id,
        model_version_id=model_ver.id if model_ver else None,
        fraud_probability=result["fraud_probability"],
        risk_score=result["risk_score"],
        risk_classification=result["risk_classification"],
        anomaly_score=result["anomaly_score"],
        shap_explanation={
            "model_identifier": result["model_identifier"],
            "top_factors": result["top_factors"],
        },
    )
    db.add(pred)

    if result["risk_classification"] in ("High", "Medium") and not txn.investigation:
        inv = Investigation(transaction_id=txn.id, status="New")
        db.add(inv)

    db.commit()
    db.refresh(pred)
    return pred


@router.post("/predict/{transaction_id}")
def predict_single(
    transaction_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_analyst_or_admin),
):
    txn = db.query(Transaction).filter(
        Transaction.id == transaction_id,
        Transaction.owner_id == current_user.id,
    ).first()
    if not txn:
        raise HTTPException(status_code=404, detail="Transaction not found")
    try:
        pred = _score_and_store(txn, db)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=503, detail=str(exc))

    log_audit_event(
        db,
        action="FRAUD_PREDICT",
        user_id=current_user.id,
        resource_type="transaction",
        resource_id=txn.id,
        details=f"Risk Score: {pred.risk_score} ({pred.risk_classification})",
    )
    return pred


@router.post("/batch-predict")
def batch_predict(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_analyst_or_admin),
):
    unscored = db.query(Transaction).filter(
        Transaction.owner_id == current_user.id,
        Transaction.risk_score.is_(None),
    ).limit(500).all()
    if not unscored:
        return {"scored_count": 0, "message": "All transactions are already scored"}
    try:
        for txn in unscored:
            _score_and_store(txn, db)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=503, detail=str(exc))

    log_audit_event(
        db,
        action="FRAUD_BATCH_PREDICT",
        user_id=current_user.id,
        resource_type="transaction",
        details=f"Batch scored {len(unscored)} transactions",
    )
    return {"scored_count": len(unscored), "message": f"Scored {len(unscored)} transactions"}


@router.get("/alerts")
def get_fraud_alerts(
    risk_level: str = "High",
    limit: int = 50,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_analyst_or_admin),
):
    query = db.query(Transaction).filter(
        Transaction.owner_id == current_user.id,
        Transaction.risk_classification == risk_level,
    )
    return query.order_by(desc(Transaction.risk_score), desc(Transaction.timestamp)).limit(limit).all()


@router.get("/predictions/{prediction_id}")
def get_prediction(
    prediction_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_analyst_or_admin),
):
    pred = (
        db.query(FraudPrediction)
        .join(Transaction)
        .filter(FraudPrediction.id == prediction_id, Transaction.owner_id == current_user.id)
        .first()
    )
    if not pred:
        raise HTTPException(status_code=404, detail="Prediction not found")
    return pred


@router.get("/predictions/{transaction_id}/explanation")
def get_transaction_explanation(
    transaction_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_analyst_or_admin),
):
    pred = (
        db.query(FraudPrediction)
        .join(Transaction)
        .filter(
            FraudPrediction.transaction_id == transaction_id,
            Transaction.owner_id == current_user.id,
        )
        .order_by(desc(FraudPrediction.predicted_at))
        .first()
    )
    if not pred:
        raise HTTPException(status_code=404, detail="No prediction/explanation found for this transaction")
    return {
        "transaction_id": transaction_id,
        "fraud_probability": pred.fraud_probability,
        "risk_score": pred.risk_score,
        "risk_classification": pred.risk_classification,
        "anomaly_score": pred.anomaly_score,
        "explanation": pred.shap_explanation,
        "predicted_at": pred.predicted_at,
    }
