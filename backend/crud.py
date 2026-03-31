from datetime import datetime
from typing import List, Optional

from sqlalchemy.orm import Session
from sqlalchemy import or_

from . import models
from .auth import hash_password, verify_password


def create_transaction(
    db: Session,
    *,
    transaction_id: str,
    card_id: str,
    transaction_amount: float,
    transaction_time: str,
    merchant_category: str,
    user_location: str,
    merchant_location: str,
    device_type: str,
    transaction_frequency: int,
    is_international: int,
    is_night_transaction: int,
    user_tx_count_24h: int = 0,
    user_avg_amount_30d: float = 0.0,
    user_std_amount_30d: float = 0.0,
    user_international_ratio_30d: float = 0.0,
    user_night_ratio_30d: float = 0.0,
    user_merchant_diversity_30d: float = 0.0,
    fraud_probability: float,
    risk_score: int,
    risk_category: str,
    status: str,
    user_id: Optional[int] = None,
) -> models.Transaction:
    tx = models.Transaction(
        transaction_id=transaction_id,
        user_id=user_id,
        card_id=card_id,
        transaction_amount=transaction_amount,
        transaction_time=transaction_time,
        merchant_category=merchant_category,
        user_location=user_location,
        merchant_location=merchant_location,
        device_type=device_type,
        transaction_frequency=transaction_frequency,
        is_international=is_international,
        is_night_transaction=is_night_transaction,
        user_tx_count_24h=user_tx_count_24h,
        user_avg_amount_30d=user_avg_amount_30d,
        user_std_amount_30d=user_std_amount_30d,
        user_international_ratio_30d=user_international_ratio_30d,
        user_night_ratio_30d=user_night_ratio_30d,
        user_merchant_diversity_30d=user_merchant_diversity_30d,
        fraud_probability=fraud_probability,
        risk_score=risk_score,
        risk_category=risk_category,
        status=status,
    )
    db.add(tx)
    db.commit()
    db.refresh(tx)
    return tx


def create_fraud_alert(
    db: Session,
    *,
    transaction: models.Transaction,
    shap_explanation,
) -> models.FraudAlert:
    alert = models.FraudAlert(
        transaction_id=transaction.id,
        shap_explanation=shap_explanation,
        status="OPEN",
    )
    db.add(alert)
    db.commit()
    db.refresh(alert)
    return alert


def list_fraud_alerts(
    db: Session, *, status: Optional[str] = None, limit: int = 100
) -> List[models.FraudAlert]:
    q = db.query(models.FraudAlert).join(models.Transaction)
    if status:
        q = q.filter(models.FraudAlert.status == status)
    return q.order_by(models.FraudAlert.created_at.desc()).limit(limit).all()


def list_review_queue(
    db: Session,
    *,
    min_risk_score: int = 40,
    limit: int = 200,
) -> List[models.Transaction]:
    """
    Return transactions that should be reviewed by bank officers.

    Rationale: relying only on risk_score > 70 alerts can lead to an empty dashboard.
    """
    q = (
        db.query(models.Transaction)
        .filter(
            or_(
                models.Transaction.status == "PENDING_VERIFICATION",
                models.Transaction.risk_score >= min_risk_score,
            )
        )
        .order_by(models.Transaction.created_at.desc())
        .limit(limit)
    )
    return q.all()


def get_transaction(db: Session, transaction_id: int) -> Optional[models.Transaction]:
    return db.query(models.Transaction).filter(models.Transaction.id == transaction_id).first()


def update_transaction_status(
    db: Session,
    *,
    transaction: models.Transaction,
    status: str,
) -> models.Transaction:
    transaction.status = status
    db.commit()
    db.refresh(transaction)
    return transaction


def resolve_alert(
    db: Session,
    *,
    transaction: models.Transaction,
    new_status: str,
) -> Optional[models.FraudAlert]:
    alert = transaction.alert
    if alert is None:
        return None
    alert.status = new_status
    alert.resolved_at = datetime.utcnow()
    db.commit()
    db.refresh(alert)
    return alert


def record_bank_action(
    db: Session,
    *,
    transaction: models.Transaction,
    action: str,
    performed_by: Optional[str],
    notes: Optional[str],
) -> models.BankAction:
    bank_action = models.BankAction(
        transaction_id=transaction.id,
        action=action,
        performed_by=performed_by,
        notes=notes,
    )
    db.add(bank_action)
    db.commit()
    db.refresh(bank_action)
    return bank_action


def get_user_by_username(db: Session, username: str) -> Optional[models.User]:
    return db.query(models.User).filter(models.User.username == username).first()


def create_user(
    db: Session,
    *,
    username: str,
    password: str,
    role: str,
    home_country: Optional[str] = None,
) -> models.User:
    user = models.User(
        username=username,
        password_hash=hash_password(password),
        role=role,
        home_country=home_country,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def authenticate_user(db: Session, *, username: str, password: str) -> Optional[models.User]:
    user = get_user_by_username(db, username=username)
    if not user or not user.password_hash:
        return None
    if not verify_password(password, user.password_hash):
        return None
    return user


def list_user_transactions(
    db: Session,
    *,
    user_id: int,
    status: Optional[str] = None,
    limit: int = 100,
) -> List[models.Transaction]:
    q = db.query(models.Transaction).filter(models.Transaction.user_id == user_id)
    if status:
        q = q.filter(models.Transaction.status == status)
    return q.order_by(models.Transaction.created_at.desc()).limit(limit).all()

