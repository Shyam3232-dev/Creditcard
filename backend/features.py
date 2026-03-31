from datetime import datetime, timedelta
from typing import Dict, Optional

import numpy as np
from sqlalchemy.orm import Session

from . import models


def compute_behavior_features(
    db: Session,
    *,
    card_id: str,
    now: Optional[datetime] = None,
) -> Dict[str, float]:
    """
    Compute behavior features from historical transactions for this card_id.

    Uses recent history to capture:
    - velocity (24h count)
    - spending baseline (30d mean/std)
    - patterns (international/night ratios)
    - merchant diversity (unique categories / total)
    """
    now = now or datetime.utcnow()
    window_24h = now - timedelta(hours=24)
    window_30d = now - timedelta(days=30)

    recent_24h = (
        db.query(models.Transaction)
        .filter(models.Transaction.card_id == card_id)
        .filter(models.Transaction.created_at >= window_24h)
        .all()
    )
    recent_30d = (
        db.query(models.Transaction)
        .filter(models.Transaction.card_id == card_id)
        .filter(models.Transaction.created_at >= window_30d)
        .all()
    )

    amounts = np.array([t.transaction_amount for t in recent_30d], dtype=float) if recent_30d else np.array([])
    is_int = np.array([t.is_international for t in recent_30d], dtype=float) if recent_30d else np.array([])
    is_night = np.array([t.is_night_transaction for t in recent_30d], dtype=float) if recent_30d else np.array([])
    merchant_cats = [t.merchant_category for t in recent_30d] if recent_30d else []

    avg_amount = float(amounts.mean()) if amounts.size else 0.0
    std_amount = float(amounts.std(ddof=0)) if amounts.size else 0.0
    intl_ratio = float(is_int.mean()) if is_int.size else 0.0
    night_ratio = float(is_night.mean()) if is_night.size else 0.0
    diversity = float(len(set(merchant_cats)) / max(1, len(merchant_cats))) if merchant_cats else 0.0

    return {
        "user_tx_count_24h": float(len(recent_24h)),
        "user_avg_amount_30d": avg_amount,
        "user_std_amount_30d": std_amount,
        "user_international_ratio_30d": intl_ratio,
        "user_night_ratio_30d": night_ratio,
        "user_merchant_diversity_30d": diversity,
    }

