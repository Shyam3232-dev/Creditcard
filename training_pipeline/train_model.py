import json
import os
from typing import Any, Dict, List, Tuple

import joblib
import numpy as np
import pandas as pd
from imblearn.over_sampling import SMOTE
from imblearn.pipeline import Pipeline as ImbPipeline
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedKFold, train_test_split
from sklearn.ensemble import RandomForestClassifier
from xgboost import XGBClassifier

from .preprocessing import build_preprocessor, get_feature_target
from .evaluation import ModelMetrics, evaluate_predictions
from .feature_engineering import add_behavior_features


def load_dataset(csv_path: str) -> pd.DataFrame:
    if not os.path.exists(csv_path):
        raise FileNotFoundError(f"Dataset not found at {csv_path}")
    df = pd.read_csv(csv_path)
    return df


def build_models() -> Dict[str, Any]:
    """Define candidate models to evaluate."""
    models: Dict[str, Any] = {
        "logistic_regression": LogisticRegression(
            max_iter=1000,
            class_weight="balanced",
            n_jobs=-1,
        ),
        "random_forest": RandomForestClassifier(
            n_estimators=200,
            max_depth=10,
            min_samples_split=5,
            min_samples_leaf=2,
            class_weight="balanced",
            n_jobs=-1,
        ),
        "xgboost": XGBClassifier(
            n_estimators=200,
            max_depth=6,
            learning_rate=0.1,
            subsample=0.8,
            colsample_bytree=0.8,
            objective="binary:logistic",
            eval_metric="logloss",
            n_jobs=-1,
            scale_pos_weight=1.0,
        ),
    }
    return models


def train_and_evaluate_models(
    X_train: pd.DataFrame,
    X_val: pd.DataFrame,
    y_train: np.ndarray,
    y_val: np.ndarray,
    preprocessor,
) -> Tuple[str, Any, Dict[str, ModelMetrics]]:
    """Train each candidate model with SMOTE and evaluate, returning the best."""
    models = build_models()
    metrics_per_model: Dict[str, ModelMetrics] = {}

    best_name: str = ""
    best_model: Any = None
    best_score: float = -1.0

    for name, clf in models.items():
        pipeline = ImbPipeline(
            steps=[
                ("preprocessor", preprocessor),
                ("smote", SMOTE(random_state=42)),
                ("clf", clf),
            ]
        )

        pipeline.fit(X_train, y_train)

        y_val_proba = pipeline.predict_proba(X_val)
        metrics = evaluate_predictions(y_val, y_val_proba)
        metrics_per_model[name] = metrics

        score = metrics.roc_auc
        if score > best_score:
            best_score = score
            best_name = name
            best_model = pipeline

    if best_model is None:
        raise RuntimeError("No model was trained successfully.")

    return best_name, best_model, metrics_per_model


def save_artifacts(
    model,
    metrics_per_model: Dict[str, ModelMetrics],
    feature_names: List[str],
    models_dir: str,
) -> None:
    os.makedirs(models_dir, exist_ok=True)
    model_path = os.path.join(models_dir, "fraud_model.pkl")
    metadata_path = os.path.join(models_dir, "feature_metadata.json")
    metrics_path = os.path.join(models_dir, "training_metrics.json")

    joblib.dump(model, model_path)

    metadata = {
        "feature_names": feature_names,
    }
    with open(metadata_path, "w", encoding="utf-8") as f:
        json.dump(metadata, f, indent=2)

    metrics_dict = {name: m.to_dict() for name, m in metrics_per_model.items()}
    with open(metrics_path, "w", encoding="utf-8") as f:
        json.dump(metrics_dict, f, indent=2)


def run_training() -> None:
    base_dir = os.path.dirname(os.path.abspath(__file__))
    data_path = os.path.join(base_dir, "..", "data", "transactions.csv")
    models_dir = os.path.join(base_dir, "..", "models")

    print(f"Loading dataset from {data_path}...")
    df = load_dataset(data_path)
    df = add_behavior_features(df)

    X, y = get_feature_target(df)

    preprocessor, num_features, cat_features = build_preprocessor(X)
    all_features = num_features + cat_features

    X_train, X_val, y_train, y_val = train_test_split(
        X,
        y,
        test_size=0.2,
        random_state=42,
        stratify=y,
    )

    print("Training candidate models (Logistic Regression, Random Forest, XGBoost)...")
    best_name, best_model, metrics_per_model = train_and_evaluate_models(
        X_train, X_val, y_train.values, y_val.values, preprocessor=preprocessor
    )

    print(f"Best model: {best_name}")
    for name, m in metrics_per_model.items():
        print(
            f"{name}: "
            f"Accuracy={m.accuracy:.3f}, Precision={m.precision:.3f}, "
            f"Recall={m.recall:.3f}, F1={m.f1:.3f}, ROC-AUC={m.roc_auc:.3f}"
        )

    print("Saving model and metadata...")
    save_artifacts(
        best_model,
        metrics_per_model=metrics_per_model,
        feature_names=all_features,
        models_dir=models_dir,
    )
    print("Training pipeline completed successfully.")


if __name__ == "__main__":
    run_training()

