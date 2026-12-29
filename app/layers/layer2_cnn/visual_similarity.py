import asyncio
from io import BytesIO
import pickle
from pathlib import Path

import numpy as np

from app.layers.layer2_cnn.phash_filter import match_phash
from app.layers.layer2_cnn.screenshot import capture_screenshot


class EfficientNetEmbedder:
    def __init__(self, model=None):
        self.model = model

    def _load_model(self):
        if self.model is None:
            try:
                from tensorflow.keras.applications import EfficientNetB0
            except ImportError as error:
                raise RuntimeError("TensorFlow is not installed; EfficientNetB0 is unavailable") from error
            self.model = EfficientNetB0(weights="imagenet", include_top=False, pooling="avg")
        return self.model

    def embed(self, image_bytes):
        from PIL import Image
        from tensorflow.keras.applications.efficientnet import preprocess_input

        image = Image.open(BytesIO(image_bytes)).convert("RGB").resize((224, 224))
        values = np.asarray(image, dtype=np.float32)[None, ...]
        return np.asarray(self._load_model().predict(preprocess_input(values), verbose=0)[0], dtype=np.float32)


def _cosine_similarity(left, right):
    left = np.asarray(left, dtype=np.float32)
    right = np.asarray(right, dtype=np.float32)
    denominator = np.linalg.norm(left) * np.linalg.norm(right)
    return float(np.dot(left, right) / denominator) if denominator else 0.0


def embedding_match(embedding, references):
    candidates = []
    for platform, reference in references.items():
        vector = reference.get("embedding") if isinstance(reference, dict) else reference
        if vector is not None:
            candidates.append((_cosine_similarity(embedding, vector), platform))
    if not candidates:
        return {"matched_platform": None, "similarity": 0.0, "cnn_score": 0.0, "stage": "cnn"}
    similarity, platform = max(candidates)
    score = similarity * 100 if similarity > 0.85 else (1 - max(0.0, similarity)) * 30
    return {
        "matched_platform": platform if similarity > 0.85 else None,
        "similarity": round(similarity, 6),
        "cnn_score": round(score, 4),
        "stage": "cnn",
    }


async def analyse(url, references, *, phash_threshold=10, embedder=None):
    screenshot = await capture_screenshot(url)
    return analyse_screenshot(screenshot, references, phash_threshold=phash_threshold, embedder=embedder)


def analyse_screenshot(screenshot, references, *, phash_threshold=10, embedder=None):
    """Apply the production visual path to captured bytes, without navigation."""
    if screenshot is None:
        return {"cnn_score": 0.0, "matched_platform": None, "stage": "unavailable"}
    result = match_phash(screenshot, references, threshold=phash_threshold)
    if result["matched_platform"] is not None:
        return result
    embedder = embedder or EfficientNetEmbedder()
    try:
        embedding = embedder.embed(screenshot)
    except RuntimeError:
        return {**result, "stage": "cnn_unavailable"}
    return embedding_match(embedding, references)


def analyse_sync(url, references, **kwargs):
    return asyncio.run(analyse(url, references, **kwargs))


def load_references(reference_path):
    with Path(reference_path).open("rb") as handle:
        return pickle.load(handle)


def build_visual_analyser(reference_path):
    references = load_references(reference_path)
    # Keep one embedder/model per application instead of constructing and
    # loading EfficientNetB0 for every scan. This removes repeated TensorFlow
    # tracing/model initialization from the request path.
    embedder = EfficientNetEmbedder()

    def analyse_url(url):
        return analyse_sync(url, references, embedder=embedder)

    return analyse_url
