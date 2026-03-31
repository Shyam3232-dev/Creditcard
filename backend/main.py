from datetime import datetime
import uuid
from typing import List, Optional

from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
import threading

from . import crud, models, schemas
from .db import Base, engine, get_db
from .ml import fraud_model_service, probability_to_risk
from utils.logging_utils import log_event
from .migrations import ensure_schema
from .features import compute_behavior_features
from .retrain import retrain_from_db

import pycountry

app = FastAPI(title="AI-Based Credit Card Fraud Detection API")

# Retraining is CPU-heavy; run it in a separate thread so the API stays responsive.
_retrain_lock = threading.Lock()
_retrain_in_progress = False

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def on_startup() -> None:
    # region agent log
    import os
    import sys

    log_event(
        hypothesis_id="D_backend_start",
        location="backend/main.py:startup",
        message="Backend startup",
        data={"cwd": os.getcwd(), "sys_executable": sys.executable},
    )
    # endregion
    Base.metadata.create_all(bind=engine)
    ensure_schema(engine)
    try:
        fraud_model_service.load()
        # region agent log
        log_event(
            hypothesis_id="D_backend_start",
            location="backend/main.py:startup",
            message="Model loaded OK",
            data={},
        )
        # endregion
    except Exception as exc:
        # region agent log
        log_event(
            hypothesis_id="D_backend_start",
            location="backend/main.py:startup",
            message="Model load failed",
            data={"error": str(exc)},
        )
        # endregion
        raise

    # Ensure a default officer exists for first-run demo
    from .db import SessionLocal

    db = SessionLocal()
    try:
        if crud.get_user_by_username(db, "bank_admin") is None:
            crud.create_user(
                db,
                username="bank_admin",
                password="bank_admin_123",
                role="officer",
                home_country="US",
            )
    finally:
        db.close()


@app.post("/simulate_transaction", response_model=schemas.TransactionResponse)
def simulate_transaction(
    request: schemas.SimulateTransactionRequest,
    db: Session = Depends(get_db),
) -> schemas.TransactionResponse:
    now = datetime.utcnow()
    tx_time = now.isoformat()

    user_location = request.user_location or "US"
    merchant_location = request.merchant_location or user_location

    is_international = 1 if user_location != merchant_location else 0
    is_night = 1 if now.hour < 6 or now.hour >= 22 else 0

    behavior = compute_behavior_features(db, card_id=request.card_number, now=now)

    # For now, we map card_number to card_id directly (demo).
    features = {
        "card_id": request.card_number,
        "transaction_amount": request.amount,
        "merchant_category": request.merchant_category,
        "user_location": user_location,
        "merchant_location": merchant_location,
        "device_type": request.device_type or "web",
        "transaction_frequency": 1,
        "is_international": is_international,
        "is_night_transaction": is_night,
        **behavior,
    }

    # region agent log
    log_event(
        hypothesis_id="E_simulate",
        location="backend/main.py:/simulate_transaction",
        message="Simulate called",
        data={
            "amount": request.amount,
            "merchant_category": request.merchant_category,
            "user_location": user_location,
            "merchant_location": merchant_location,
        },
    )
    # endregion

    proba, shap_reasons = fraud_model_service.predict_proba(features)
    risk_score, risk_category = probability_to_risk(proba)

    # region agent log
    log_event(
        hypothesis_id="E_simulate",
        location="backend/main.py:/simulate_transaction",
        message="Scored transaction",
        data={"proba": proba, "risk_score": risk_score, "risk_category": risk_category},
    )
    # endregion

    if risk_category == "SAFE":
        status = "APPROVED"
    elif risk_category == "SUSPICIOUS":
        status = "PENDING_VERIFICATION"
    else:
        status = "PENDING_VERIFICATION"

    transaction_id = f"SIM-{uuid.uuid4().hex[:10]}"

    tx = crud.create_transaction(
        db,
        transaction_id=transaction_id,
        card_id=features["card_id"],
        transaction_amount=features["transaction_amount"],
        transaction_time=tx_time,
        merchant_category=features["merchant_category"],
        user_location=features["user_location"],
        merchant_location=features["merchant_location"],
        device_type=features["device_type"],
        transaction_frequency=features["transaction_frequency"],
        is_international=features["is_international"],
        is_night_transaction=features["is_night_transaction"],
        user_tx_count_24h=int(behavior["user_tx_count_24h"]),
        user_avg_amount_30d=float(behavior["user_avg_amount_30d"]),
        user_std_amount_30d=float(behavior["user_std_amount_30d"]),
        user_international_ratio_30d=float(behavior["user_international_ratio_30d"]),
        user_night_ratio_30d=float(behavior["user_night_ratio_30d"]),
        user_merchant_diversity_30d=float(behavior["user_merchant_diversity_30d"]),
        fraud_probability=proba,
        risk_score=risk_score,
        risk_category=risk_category,
        status=status,
        user_id=request.user_id,
    )

    if risk_score > 70:
        human_reasons = _format_shap_reasons(shap_reasons)
        crud.create_fraud_alert(db, transaction=tx, shap_explanation=human_reasons)
        # region agent log
        log_event(
            hypothesis_id="E_simulate",
            location="backend/main.py:/simulate_transaction",
            message="Fraud alert created",
            data={"tx_db_id": tx.id, "risk_score": risk_score},
        )
        # endregion

    return tx


def _format_shap_reasons(shap_reasons: dict) -> List[dict]:
    human_readable = []
    mapping = {
        "transaction_amount": "Unusually high transaction amount",
        "transaction_frequency": "Abnormally high transaction frequency",
        "is_international": "International transaction",
        "is_night_transaction": "Late-night transaction",
        "merchant_category": "Merchant category associated with risk",
    }
    for feature, value in shap_reasons.items():
        description = mapping.get(feature, f"Contribution from {feature}")
        human_readable.append({"feature": feature, "impact": value, "description": description})
    return human_readable


@app.post("/predict", response_model=schemas.PredictResponse)
def predict(
    request: schemas.PredictRequest,
) -> schemas.PredictResponse:
    features = request.dict()
    proba, _ = fraud_model_service.predict_proba(features)
    risk_score, risk_category = probability_to_risk(proba)
    return schemas.PredictResponse(
        fraud_probability=proba,
        risk_score=risk_score,
        risk_category=risk_category,
    )


@app.get("/fraud_alerts", response_model=List[schemas.FraudAlertResponse])
def get_fraud_alerts(
    status: Optional[str] = None,
    limit: int = 100,
    db: Session = Depends(get_db),
) -> List[schemas.FraudAlertResponse]:
    alerts = crud.list_fraud_alerts(db, status=status, limit=limit)
    return alerts


@app.get("/review_queue", response_model=List[schemas.ReviewQueueItemResponse])
def get_review_queue(
    min_risk_score: int = 40,
    limit: int = 200,
    db: Session = Depends(get_db),
) -> List[schemas.ReviewQueueItemResponse]:
    txs = crud.list_review_queue(db, min_risk_score=min_risk_score, limit=limit)
    items: List[schemas.ReviewQueueItemResponse] = []
    for tx in txs:
        alert = tx.alert
        items.append(
            schemas.ReviewQueueItemResponse(
                transaction=tx,
                alert_id=(alert.id if alert else None),
                alert_status=(alert.status if alert else None),
                alert_created_at=(alert.created_at if alert else None),
                alert_resolved_at=(alert.resolved_at if alert else None),
                shap_explanation=(alert.shap_explanation if alert else None),
            )
        )
    return items


@app.post("/approve_transaction")
def approve_transaction(
    request: schemas.ApproveBlockRequest,
    db: Session = Depends(get_db),
) -> dict:
    tx = crud.get_transaction(db, transaction_id=request.transaction_id)
    if tx is None:
        raise HTTPException(status_code=404, detail="Transaction not found")

    crud.update_transaction_status(db, transaction=tx, status="APPROVED")
    crud.resolve_alert(db, transaction=tx, new_status="APPROVED")
    crud.record_bank_action(
        db,
        transaction=tx,
        action="APPROVE",
        performed_by=request.officer_name,
        notes=request.notes,
    )
    return {"message": "Transaction approved."}


@app.post("/block_transaction")
def block_transaction(
    request: schemas.ApproveBlockRequest,
    db: Session = Depends(get_db),
) -> dict:
    tx = crud.get_transaction(db, transaction_id=request.transaction_id)
    if tx is None:
        raise HTTPException(status_code=404, detail="Transaction not found")

    crud.update_transaction_status(db, transaction=tx, status="BLOCKED")
    crud.resolve_alert(db, transaction=tx, new_status="BLOCKED")
    crud.record_bank_action(
        db,
        transaction=tx,
        action="BLOCK",
        performed_by=request.officer_name,
        notes=request.notes,
    )
    return {"message": "Transaction blocked."}


@app.post("/auth/login", response_model=schemas.LoginResponse)
def login(request: schemas.LoginRequest, db: Session = Depends(get_db)) -> schemas.LoginResponse:
    user = crud.authenticate_user(db, username=request.username, password=request.password)
    if not user:
        raise HTTPException(status_code=401, detail="Invalid username/password")
    return schemas.LoginResponse(
        user_id=user.id,
        username=user.username,
        role=user.role,
        home_country=user.home_country,
    )


@app.post("/bank/create_user", response_model=schemas.UserResponse)
def bank_create_user(
    request: schemas.CreateUserRequest,
    officer_user_id: int,
    db: Session = Depends(get_db),
) -> schemas.UserResponse:
    officer = db.query(models.User).filter(models.User.id == officer_user_id).first()
    if not officer or officer.role != "officer":
        raise HTTPException(status_code=403, detail="Officer access required")
    if crud.get_user_by_username(db, request.username):
        raise HTTPException(status_code=409, detail="Username already exists")
    user = crud.create_user(
        db,
        username=request.username,
        password=request.password,
        role="customer",
        home_country=request.home_country,
    )
    return user


@app.get("/countries")
def get_countries() -> List[dict]:
    return [{"code": c.alpha_2, "name": c.name} for c in pycountry.countries]


@app.get("/merchant_categories")
def get_merchant_categories() -> List[str]:
    return [
        "groceries",
        "electronics",
        "travel",
        "restaurants",
        "online_subscription",
        "gaming",
        "fuel",
        "fashion",
    ]


@app.get("/my_transactions", response_model=List[schemas.MyTransactionResponse])
def my_transactions(
    user_id: int,
    status: Optional[str] = None,
    limit: int = 100,
    db: Session = Depends(get_db),
) -> List[schemas.MyTransactionResponse]:
    txs = crud.list_user_transactions(db, user_id=user_id, status=status, limit=limit)
    return txs

def _retrain_job() -> None:
    # Note: uses synthetic baseline training pipeline for demo.
    from .db import SessionLocal

    db = SessionLocal()
    try:
        retrain_from_db(db)
        fraud_model_service.load()
    finally:
        db.close()

    global _retrain_in_progress
    with _retrain_lock:
        _retrain_in_progress = False


@app.post("/model/retrain")
def retrain_model() -> dict:
    global _retrain_in_progress
    with _retrain_lock:
        if _retrain_in_progress:
            return {"message": "Retrain already running. Refresh in ~1-2 minutes."}
        _retrain_in_progress = True

    t = threading.Thread(target=_retrain_job, daemon=True)
    t.start()
    return {"message": "Retrain started in background. Refresh in ~1-2 minutes."}

