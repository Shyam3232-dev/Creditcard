from datetime import datetime

from sqlalchemy import (
    JSON,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
)
from sqlalchemy.orm import relationship

from .db import Base


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String, unique=True, index=True, nullable=False)
    password_hash = Column(String, nullable=True)
    role = Column(String, default="customer")
    home_country = Column(String, nullable=True)

    actions = relationship("BankAction", back_populates="user")
    transactions = relationship("Transaction", back_populates="user")


class Transaction(Base):
    __tablename__ = "transactions"

    id = Column(Integer, primary_key=True, index=True)
    transaction_id = Column(String, unique=True, index=True, nullable=False)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    card_id = Column(String, index=True, nullable=False)
    transaction_amount = Column(Float, nullable=False)
    transaction_time = Column(String, nullable=False)
    merchant_category = Column(String, nullable=False)
    user_location = Column(String, nullable=False)
    merchant_location = Column(String, nullable=False)
    device_type = Column(String, nullable=False)
    transaction_frequency = Column(Integer, nullable=False)
    is_international = Column(Integer, nullable=False)
    is_night_transaction = Column(Integer, nullable=False)

    user_tx_count_24h = Column(Integer, nullable=True)
    user_avg_amount_30d = Column(Float, nullable=True)
    user_std_amount_30d = Column(Float, nullable=True)
    user_international_ratio_30d = Column(Float, nullable=True)
    user_night_ratio_30d = Column(Float, nullable=True)
    user_merchant_diversity_30d = Column(Float, nullable=True)

    fraud_probability = Column(Float, nullable=True)
    risk_score = Column(Integer, nullable=True)
    risk_category = Column(String, nullable=True)
    status = Column(String, default="PENDING_VERIFICATION")

    created_at = Column(DateTime, default=datetime.utcnow)

    alert = relationship("FraudAlert", back_populates="transaction", uselist=False)
    actions = relationship("BankAction", back_populates="transaction")
    user = relationship("User", back_populates="transactions")


class FraudAlert(Base):
    __tablename__ = "fraud_alerts"

    id = Column(Integer, primary_key=True, index=True)
    transaction_id = Column(Integer, ForeignKey("transactions.id"), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    resolved_at = Column(DateTime, nullable=True)
    status = Column(String, default="OPEN")
    shap_explanation = Column(JSON, nullable=True)

    transaction = relationship("Transaction", back_populates="alert")


class BankAction(Base):
    __tablename__ = "bank_actions"

    id = Column(Integer, primary_key=True, index=True)
    transaction_id = Column(Integer, ForeignKey("transactions.id"), nullable=False)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    action = Column(String, nullable=False)
    notes = Column(String, nullable=True)
    performed_by = Column(String, nullable=True)
    performed_at = Column(DateTime, default=datetime.utcnow)

    transaction = relationship("Transaction", back_populates="actions")
    user = relationship("User", back_populates="actions")

