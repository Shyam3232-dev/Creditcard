from typing import List

import pandas as pd
from sqlalchemy.orm import Session

from training_pipeline.train_model import load_dataset, run_training
from . import models


def _get_labeled_transactions(db: Session) -> pd.DataFrame:
    """
    Optional labeled data source from bank actions.
    We only use transactions that have at least one bank_action.
    APPROVE -> label 0, BLOCK -> label 1.
    If multiple actions exist, BLOCK wins.
    """
    q = db.query(models.Transaction).join(models.BankAction)
    rows: List[models.Transaction] = q.all()
    if not rows:
        return pd.DataFrame()

    records = []
    for tx in rows:
        actions = tx.actions or []
        if not actions:
            continue
        # If any BLOCK, treat as fraud; else APPROVE as non-fraud.
        has_block = any(a.action == "BLOCK" for a in actions)
        has_approve = any(a.action == "APPROVE" for a in actions)
        if not (has_block or has_approve):
            continue
        fraud_label = 1 if has_block else 0
        records.append(
            {
                "transaction_id": tx.transaction_id,
                "card_id": tx.card_id,
                "transaction_amount": tx.transaction_amount,
                "transaction_time": tx.transaction_time,
                "merchant_category": tx.merchant_category,
                "user_location": tx.user_location,
                "merchant_location": tx.merchant_location,
                "device_type": tx.device_type,
                "transaction_frequency": tx.transaction_frequency,
                "is_international": tx.is_international,
                "is_night_transaction": tx.is_night_transaction,
                "fraud_label": fraud_label,
            }
        )

    return pd.DataFrame.from_records(records)


def retrain_from_db(db: Session) -> None:
    """
    Demo-friendly retraining:
    - Load synthetic CSV.
    - Optionally blend in bank-labeled transactions from SQLite.
    - Save merged CSV and run the training pipeline.
    """
    base_path = "data/transactions.csv"
    df = load_dataset(base_path)
    labeled_df = _get_labeled_transactions(db)
    if not labeled_df.empty:
        merged = pd.concat([df, labeled_df], ignore_index=True)
        merged = merged.drop_duplicates(subset=["transaction_id"])
        merged.to_csv(base_path, index=False)
    run_training()

