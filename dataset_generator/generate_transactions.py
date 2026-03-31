import os
import random
from datetime import datetime, timedelta
from typing import List

import numpy as np
import pandas as pd
from faker import Faker


def generate_synthetic_transactions(
    n_transactions: int = 100_000,
    fraud_ratio_min: float = 0.02,
    fraud_ratio_max: float = 0.05,
    random_seed: int = 42,
) -> pd.DataFrame:
    """
    Generate a realistic synthetic credit card transaction dataset.

    Columns:
        - transaction_id
        - card_id
        - transaction_amount
        - transaction_time
        - merchant_category
        - user_location
        - merchant_location
        - device_type
        - transaction_frequency
        - is_international
        - is_night_transaction
        - fraud_label
    """
    rng = np.random.default_rng(random_seed)
    fake = Faker()
    Faker.seed(random_seed)
    random.seed(random_seed)

    merchant_categories: List[str] = [
        "groceries",
        "electronics",
        "travel",
        "restaurants",
        "online_subscription",
        "gaming",
        "fuel",
        "fashion",
    ]
    device_types: List[str] = ["mobile", "web", "pos_terminal"]

    n_cards = max(5_000, n_transactions // 20)
    card_ids = [f"CARD-{i:05d}" for i in range(n_cards)]
    card_home_country = {card_id: fake.country_code() for card_id in card_ids}

    start_date = datetime.now() - timedelta(days=60)

    records = []

    target_fraud_min = int(n_transactions * fraud_ratio_min)
    target_fraud_max = int(n_transactions * fraud_ratio_max)

    fraud_count = 0

    for tx_idx in range(n_transactions):
        card_id = rng.choice(card_ids)
        home_country = card_home_country[card_id]

        tx_time = start_date + timedelta(
            seconds=int(rng.uniform(0, 60 * 60 * 24 * 60))
        )
        hour = tx_time.hour
        is_night = 1 if hour < 6 or hour >= 22 else 0

        merchant_category = rng.choice(merchant_categories)

        if rng.uniform() < 0.9:
            merchant_country = home_country
            is_international = 0
        else:
            other_country = fake.country_code()
            while other_country == home_country:
                other_country = fake.country_code()
            merchant_country = other_country
            is_international = 1

        user_location = home_country
        merchant_location = merchant_country

        device_type = rng.choice(device_types, p=[0.5, 0.4, 0.1])

        base_amount = float(np.exp(rng.normal(loc=3.0, scale=0.8)))

        if merchant_category in {"electronics", "travel", "fashion"}:
            base_amount *= rng.uniform(1.2, 2.5)

        if is_international:
            base_amount *= rng.uniform(1.3, 3.0)

        transaction_amount = round(base_amount, 2)

        transaction_frequency = max(1, int(rng.poisson(lam=2)))

        high_amount = transaction_amount > 500
        location_change = is_international or merchant_location != user_location
        freq_spike = transaction_frequency > 5

        fraud_score = 0
        if high_amount:
            fraud_score += 1.5
        if location_change:
            fraud_score += 1.5
        if is_night:
            fraud_score += 1.0
        if freq_spike:
            fraud_score += 1.0

        if fraud_score >= 3.0 and fraud_count < target_fraud_max:
            base_fraud_prob = 0.8
        elif fraud_score >= 2.0 and fraud_count < target_fraud_max:
            base_fraud_prob = 0.4
        else:
            base_fraud_prob = 0.02

        is_fraud = 1 if rng.uniform() < base_fraud_prob else 0

        if is_fraud and fraud_count < target_fraud_max:
            fraud_count += 1
        elif is_fraud and fraud_count >= target_fraud_max:
            is_fraud = 0

        records.append(
            {
                "transaction_id": f"TX-{tx_idx:06d}",
                "card_id": card_id,
                "transaction_amount": transaction_amount,
                "transaction_time": tx_time.isoformat(),
                "merchant_category": merchant_category,
                "user_location": user_location,
                "merchant_location": merchant_location,
                "device_type": device_type,
                "transaction_frequency": transaction_frequency,
                "is_international": is_international,
                "is_night_transaction": is_night,
                "fraud_label": is_fraud,
            }
        )

    df = pd.DataFrame.from_records(records)

    current_ratio = df["fraud_label"].mean()
    if current_ratio < fraud_ratio_min:
        deficit = int(fraud_ratio_min * n_transactions) - int(current_ratio * n_transactions)
        non_fraud_indices = df.index[df["fraud_label"] == 0].to_list()
        boost_indices = rng.choice(non_fraud_indices, size=min(deficit, len(non_fraud_indices)), replace=False)
        df.loc[boost_indices, "fraud_label"] = 1

    return df


def main() -> None:
    df = generate_synthetic_transactions()

    output_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data")
    os.makedirs(output_dir, exist_ok=True)
    output_path = os.path.join(output_dir, "transactions.csv")

    df.to_csv(output_path, index=False)
    fraud_ratio = df["fraud_label"].mean()
    print(f"Saved {len(df)} transactions to {output_path}")
    print(f"Fraud ratio: {fraud_ratio:.4f} ({fraud_ratio * 100:.2f}%)")


if __name__ == "__main__":
    main()

