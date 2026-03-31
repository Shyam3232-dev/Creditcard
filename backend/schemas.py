from datetime import datetime
from typing import Any, List, Optional

from pydantic import BaseModel
from pydantic.config import ConfigDict


class TransactionBase(BaseModel):
    card_id: str
    transaction_amount: float
    merchant_category: str
    user_location: str
    merchant_location: str
    device_type: str
    transaction_frequency: int
    is_international: int
    is_night_transaction: int
    user_tx_count_24h: float = 0.0
    user_avg_amount_30d: float = 0.0
    user_std_amount_30d: float = 0.0
    user_international_ratio_30d: float = 0.0
    user_night_ratio_30d: float = 0.0
    user_merchant_diversity_30d: float = 0.0


class SimulateTransactionRequest(BaseModel):
    card_number: str
    amount: float
    merchant_category: str
    user_location: Optional[str] = None
    merchant_location: Optional[str] = None
    device_type: Optional[str] = "web"
    user_id: Optional[int] = None


class PredictRequest(TransactionBase):
    pass


class TransactionResponse(TransactionBase):
    id: int
    transaction_id: str
    transaction_time: str
    fraud_probability: float
    risk_score: int
    risk_category: str
    status: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class FraudAlertResponse(BaseModel):
    id: int
    status: str
    created_at: datetime
    resolved_at: Optional[datetime]
    shap_explanation: Optional[Any]
    transaction: TransactionResponse

    model_config = ConfigDict(from_attributes=True)


class ReviewQueueItemResponse(BaseModel):
    transaction: TransactionResponse
    alert_id: Optional[int] = None
    alert_status: Optional[str] = None
    alert_created_at: Optional[datetime] = None
    alert_resolved_at: Optional[datetime] = None
    shap_explanation: Optional[Any] = None


class MyTransactionResponse(TransactionResponse):
    pass



class ApproveBlockRequest(BaseModel):
    transaction_id: int
    officer_name: Optional[str] = None
    notes: Optional[str] = None


class PredictResponse(BaseModel):
    fraud_probability: float
    risk_score: int
    risk_category: str


class LoginRequest(BaseModel):
    username: str
    password: str


class LoginResponse(BaseModel):
    user_id: int
    username: str
    role: str
    home_country: Optional[str] = None


class CreateUserRequest(BaseModel):
    username: str
    password: str
    home_country: Optional[str] = None


class UserResponse(BaseModel):
    id: int
    username: str
    role: str
    home_country: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)

