from time import perf_counter
from math import isfinite

from flask import current_app, has_app_context

from app.config import Config

from app.layers.layer1_xgboost.async_fetcher import extract_features_with_context
from app.layers.layer1_xgboost.explainer import URLExplainer
from app.layers.layer3_db import cache, repository
from app.layers.layer3_db.trusted_domains import is_trusted_root_url


class DecisionEngine:
    def __init__(self, classifier=None, visual_analyser=None, feature_loader=None):
        self.classifier = classifier
        self.visual_analyser = visual_analyser
        self.feature_loader = feature_loader or extract_features_with_context

    @staticmethod
    def decision_policy():
        config = current_app.config if has_app_context() else {}
        policy = {name: float(config.get(name, getattr(Config, name))) for name in (
            "SAFE_THRESHOLD", "PHISHING_THRESHOLD", "L1_LOW_CONFIDENCE", "L1_HIGH_CONFIDENCE",
        )}
        if not all(isfinite(value) for value in policy.values()):
            raise ValueError("Decision thresholds must be finite")
        if not 0 <= policy["SAFE_THRESHOLD"] < policy["PHISHING_THRESHOLD"] <= 100:
            raise ValueError("Require 0 <= SAFE_THRESHOLD < PHISHING_THRESHOLD <= 100")
        if not 0 <= policy["L1_LOW_CONFIDENCE"] < policy["L1_HIGH_CONFIDENCE"] <= 1:
            raise ValueError("Require 0 <= L1_LOW_CONFIDENCE < L1_HIGH_CONFIDENCE <= 1")
        return policy

    @staticmethod
    def verdict_for(score):
        policy = DecisionEngine.decision_policy()
        if score <= policy["SAFE_THRESHOLD"]:
            return "SAFE"
        if score < policy["PHISHING_THRESHOLD"]:
            return "SUSPICIOUS"
        return "PHISHING"

    def scan(self, url, force_visual=False):
        started = perf_counter()
        policy = self.decision_policy()
        normalized_url = url.strip() if isinstance(url, str) else url
        if not normalized_url:
            raise ValueError("url must be a non-empty string")

        if repository.hard_override_check(normalized_url):
            result = self._result(
                normalized_url,
                verdict="PHISHING",
                final_score=100.0,
                layer_scores={"ml_score": 0.0, "cnn_score": 0.0, "db_score": 100.0},
                visual_analysis={"stage": "db_override", "cnn_score": 0.0, "matched_platform": None},
                processing_path=["cache_miss", "db_override"],
                shap_values=[],
                started=started,
            )
            cache.set_cached(normalized_url, result)
            return result

        if is_trusted_root_url(normalized_url):
            result = self._result(
                normalized_url,
                verdict="SAFE",
                final_score=0.0,
                layer_scores={"ml_score": 0.0, "cnn_score": 0.0, "db_score": 0.0},
                visual_analysis={"stage": "trusted_domain", "cnn_score": 0.0, "matched_platform": None},
                processing_path=["cache_miss", "db_miss", "trusted_domain_allowlist"],
                shap_values=[],
                started=started,
            )
            cache.set_cached(normalized_url, result)
            return result

        cached = cache.get_cached(normalized_url)
        if cached and "recommended_action" in cached and "features" in cached and (
            not force_visual or cached.get("force_visual")
        ) and cached.get("decision_policy") == policy:
            cached["cached"] = True
            cached["processing_path"] = ["cache_hit"]
            cached["scan_time_ms"] = round((perf_counter() - started) * 1000, 2)
            return cached

        if self.classifier is None:
            raise RuntimeError("Layer 1 model is unavailable; train and load a classifier before scanning")

        features = self._load_features(normalized_url)
        ml_result = self.classifier.predict(features)
        ml_score = ml_result["ml_score"]
        shap_values = URLExplainer(self.classifier).explain(features)
        path = ["cache_miss", "db_miss", "L1_xgboost"]
        db_score = repository.get_db_score(normalized_url)

        if (ml_score >= policy["L1_HIGH_CONFIDENCE"] * 100 or ml_score <= policy["L1_LOW_CONFIDENCE"] * 100) and not force_visual:
            final_score = ml_score
            path.append("L1_confidence_gate")
            cnn_score = 0.0
            visual_result = {"stage": "confidence_gate", "cnn_score": 0.0, "matched_platform": None}
        else:
            visual_result = self._visual_analysis(normalized_url)
            cnn_score = float(visual_result.get("cnn_score", 0.0))
            path.append("L2_visual_forced" if force_visual else ("L2_visual" if self.visual_analyser else "L2_skipped_unavailable"))
            if visual_result.get("stage") in {"unavailable", "cnn_unavailable"}:
                final_score = ml_score
                path.append("L2_unavailable_fallback")
            else:
                final_score = (ml_score * 0.50) + (cnn_score * 0.30) + (db_score * 0.20)

        result = self._result(
            normalized_url,
            verdict=self.verdict_for(final_score),
            final_score=final_score,
            layer_scores={"ml_score": ml_score, "cnn_score": cnn_score, "db_score": db_score},
            visual_analysis=visual_result,
            processing_path=path,
            shap_values=shap_values,
            started=started,
        )
        result["features"] = features
        result["force_visual"] = force_visual
        cache.set_cached(normalized_url, result)
        return result

    def _load_features(self, url):
        result = self.feature_loader(url)
        if hasattr(result, "__await__"):
            import asyncio

            return asyncio.run(result)
        return result

    def _visual_analysis(self, url):
        if not self.visual_analyser:
            return {"stage": "unavailable", "cnn_score": 0.0, "matched_platform": None}
        result = self.visual_analyser(url)
        if isinstance(result, dict):
            return {"stage": result.get("stage", "cnn"), "cnn_score": result.get("cnn_score", 0.0), "matched_platform": result.get("matched_platform")}
        return {"stage": "cnn", "cnn_score": float(result), "matched_platform": None}

    @staticmethod
    def _result(url, verdict, final_score, layer_scores, visual_analysis, processing_path, shap_values, started):
        return {
            "url": url,
            "verdict": verdict,
            "recommended_action": {
                "PHISHING": "BLOCK",
                "SUSPICIOUS": "ALERT",
                "SAFE": "ALLOW",
            }[verdict],
            "final_score": round(float(final_score), 4),
            "layer_scores": {key: round(float(value), 4) for key, value in layer_scores.items()},
            "visual_analysis": visual_analysis,
            "shap_values": shap_values,
            "processing_path": processing_path,
            "cached": False,
            "features": None,
            "decision_policy": DecisionEngine.decision_policy(),
            "scan_time_ms": round((perf_counter() - started) * 1000, 2),
        }
