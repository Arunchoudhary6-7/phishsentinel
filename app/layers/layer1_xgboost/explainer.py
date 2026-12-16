import numpy as np


class URLExplainer:
    def __init__(self, classifier):
        self.classifier = classifier
        self._explainer = None

    def _base_estimator(self):
        model = self.classifier.model
        calibrated = getattr(model, "calibrated_classifiers_", None)
        if calibrated:
            fitted = calibrated[0]
            return getattr(fitted, "estimator", getattr(fitted, "base_estimator", model))
        return model

    def explain(self, features, top_n=5):
        estimator = self._base_estimator()
        if not hasattr(estimator, "get_booster"):
            return []
        if self._explainer is None:
            import shap

            self._explainer = shap.TreeExplainer(estimator)
        values = np.asarray([[features[name] for name in self.classifier.feature_names]], dtype=float)
        shap_values = self._explainer.shap_values(values)
        if isinstance(shap_values, list):
            shap_values = shap_values[-1]
        contributions = np.asarray(shap_values)[0]
        ranked = sorted(
            zip(self.classifier.feature_names, contributions),
            key=lambda item: abs(float(item[1])),
            reverse=True,
        )
        return [
            {"feature": name, "contribution": round(float(value), 6)}
            for name, value in ranked[:top_n]
        ]