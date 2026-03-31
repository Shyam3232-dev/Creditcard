from __future__ import annotations

from datetime import datetime, timedelta
from typing import Tuple

import numpy as np
import pandas as pd


def add_behavior_features(df: pd.DataFrame) -> pd.DataFrame:
    """
    Add simple behavior-based features derived from transaction history per card_id.

    This is deterministic and computed from the dataset itself (good for demos).
    """
    df = df.copy()
    df["transaction_time"] = pd.to_datetime(df["transaction_time"], errors="coerce")
    df = df.sort_values(["card_id", "transaction_time"])

    # Rolling counts in last 24h per card_id
    df["user_tx_count_24h"] = 0.0
    df["user_avg_amount_30d"] = 0.0
    df["user_std_amount_30d"] = 0.0
    df["user_international_ratio_30d"] = 0.0
    df["user_night_ratio_30d"] = 0.0
    df["user_merchant_diversity_30d"] = 0.0

    for card_id, g in df.groupby("card_id", sort=False):
        times = g["transaction_time"]
        amounts = g["transaction_amount"].astype(float).values
        is_int = g["is_international"].astype(float).values
        is_night = g["is_night_transaction"].astype(float).values
        cats = g["merchant_category"].astype(str).values

        idxs = g.index.to_numpy()
        for i, idx in enumerate(idxs):
            t = times.loc[idx]
            if pd.isna(t):
                continue
            w24 = t - timedelta(hours=24)
            w30 = t - timedelta(days=30)

            mask24 = (times <= t) & (times >= w24)
            mask30 = (times <= t) & (times >= w30)

            a30 = amounts[mask30.values]
            i30 = is_int[mask30.values]
            n30 = is_night[mask30.values]
            c30 = cats[mask30.values]

            df.loc[idx, "user_tx_count_24h"] = float(mask24.sum())
            df.loc[idx, "user_avg_amount_30d"] = float(a30.mean()) if a30.size else 0.0
            df.loc[idx, "user_std_amount_30d"] = float(a30.std(ddof=0)) if a30.size else 0.0
            df.loc[idx, "user_international_ratio_30d"] = float(i30.mean()) if i30.size else 0.0
            df.loc[idx, "user_night_ratio_30d"] = float(n30.mean()) if n30.size else 0.0
            df.loc[idx, "user_merchant_diversity_30d"] = float(len(set(c30)) / max(1, len(c30))) if c30.size else 0.0

    return df

