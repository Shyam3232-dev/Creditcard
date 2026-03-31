import json
import os
from typing import Any, Dict, List, Tuple

import joblib
import numpy as np
import shap

from utils.logging_utils import log_event

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MODELS_DIR = os.path.join(BASE_DIR, "..", "models")


class FraudModelService:
    def __init__(self) -> None:
        self.model = None
        self.feature_names: List[str] = []
        self.explainer = None

    def load(self) -> None:
        model_path = os.path.join(MODELS_DIR, "fraud_model.pkl")
        metadata_path = os.path.join(MODELS_DIR, "feature_metadata.json")

        # region agent log
        log_event(
            hypothesis_id="D_backend_start",
            location="backend/ml.py:load",
            message="Loading model artifacts",
            data={"model_path": model_path, "metadata_path": metadata_path},
        )
        # endregion

        if not os.path.exists(model_path):
            raise FileNotFoundError(
                f"Model file not found at {model_path}. Run the training pipeline first."
            )

        self.model = joblib.load(model_path)

        if os.path.exists(metadata_path):
            with open(metadata_path, "r", encoding="utf-8") as f:
                metadata = json.load(f)
            self.feature_names = metadata.get("feature_names", [])

        try:
            background = np.zeros((100, len(self.feature_names))) if self.feature_names else None
            if background is not None:
                self.explainer = shap.Explainer(self.model.named_steps["clf"], background)
        except Exception:
            self.explainer = None
        # region agent log
        log_event(
            hypothesis_id="D_backend_start",
            location="backend/ml.py:load",
            message="Model artifacts loaded",
            data={
                "has_model": self.model is not None,
                "feature_names_len": len(self.feature_names),
                "has_explainer": self.explainer is not None,
            },
        )
        # endregion

    def predict_proba(self, features: Dict[str, Any]) -> Tuple[float, Dict[str, float]]:
        if self.model is None:
            raise RuntimeError("Model not loaded.")

        import pandas as pd

        df = pd.DataFrame([features])
        proba = self.model.predict_proba(df)[0, 1]
        shap_reasons: Dict[str, float] = {}

        if self.explainer is not None and self.feature_names:
            try:
                shap_values = self.explainer(df)[0].values
                values = np.abs(shap_values)
                top_indices = values.argsort()[-3:][::-1]
                for idx in top_indices:
                    if idx < len(self.feature_names):
                        shap_reasons[self.feature_names[idx]] = float(shap_values[idx])
            except Exception:
                shap_reasons = {}

        return float(proba), shap_reasons


def probability_to_risk(probability: float) -> Tuple[int, str]:
    risk_score = int(round(probability * 100))
    if risk_score <= 40:
        category = "SAFE"
    elif risk_score <= 70:
        category = "SUSPICIOUS"
    else:
        category = "HIGH_RISK"
    return risk_score, category


fraud_model_service = FraudModelService()

