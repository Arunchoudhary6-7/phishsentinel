from pathlib import Path

import joblib
import numpy as np

from app.layers.layer1_xgboost.feature_extractor import FEATURE_NAMES


class URLClassifier:
    def __init__(self, model=None, feature_names=FEATURE_NAMES):
        self.model = model
        self.feature_names = tuple(feature_names)

    @classmethod
    def load(cls, model_path):
        artifact = joblib.load(model_path)
        if isinstance(artifact, dict):
            return cls(artifact["model"], artifact.get("feature_names", FEATURE_NAMES))
        return cls(artifact)

    def save(self, model_path):
        path = Path(model_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        joblib.dump({"model": self.model, "feature_names": self.feature_names}, path)

    def predict(self, features):
        if self.model is None:
            raise RuntimeError("classifier model is not loaded")
        values = [features[name] for name in self.feature_names]
        probability = float(self.model.predict_proba(np.asarray([values], dtype=float))[0][1])
        return {"ml_probability": probability, "ml_score": probability * 100}