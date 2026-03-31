from typing import List, Tuple

import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import OneHotEncoder, StandardScaler


def get_feature_target(df: pd.DataFrame) -> Tuple[pd.DataFrame, pd.Series]:
    """Split the full dataframe into features X and target y."""
    if "fraud_label" not in df.columns:
        raise ValueError("Expected column 'fraud_label' in dataframe.")
    X = df.drop(columns=["fraud_label"])
    y = df["fraud_label"].astype(int)
    return X, y


def build_preprocessor(X: pd.DataFrame) -> Tuple[ColumnTransformer, List[str], List[str]]:
    """
    Build a ColumnTransformer that scales numeric features and one-hot encodes categoricals.

    Returns:
        preprocessor, numeric_features, categorical_features
    """
    numeric_features = [
        "transaction_amount",
        "transaction_frequency",
        "is_international",
        "is_night_transaction",
        "user_tx_count_24h",
        "user_avg_amount_30d",
        "user_std_amount_30d",
        "user_international_ratio_30d",
        "user_night_ratio_30d",
        "user_merchant_diversity_30d",
    ]

    categorical_features = [
        "card_id",
        "merchant_category",
        "user_location",
        "merchant_location",
        "device_type",
    ]

    # Ensure all expected columns exist
    missing = set(numeric_features + categorical_features) - set(X.columns)
    if missing:
        raise ValueError(f"Missing expected feature columns: {missing}")

    numeric_transformer = StandardScaler()
    categorical_transformer = OneHotEncoder(handle_unknown="ignore")

    preprocessor = ColumnTransformer(
        transformers=[
            ("num", numeric_transformer, numeric_features),
            ("cat", categorical_transformer, categorical_features),
        ]
    )

    return preprocessor, numeric_features, categorical_features

