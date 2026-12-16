from io import BytesIO


def _hash(image_bytes):
    import imagehash
    from PIL import Image

    return imagehash.phash(Image.open(BytesIO(image_bytes)))


def match_phash(image_bytes, references, threshold=10):
    """Return the closest trusted visual match and a pHash threat score."""
    if not image_bytes or not references:
        return {"matched_platform": None, "distance": None, "cnn_score": 0.0, "stage": "phash"}
    image_hash = _hash(image_bytes)
    matches = []
    for platform, reference in references.items():
        reference_hash = reference.get("phash") if isinstance(reference, dict) else reference
        if reference_hash is None:
            continue
        if isinstance(reference_hash, str):
            import imagehash

            reference_hash = imagehash.hex_to_hash(reference_hash)
        elif isinstance(reference_hash, (bytes, bytearray)):
            reference_hash = _hash(reference_hash)
        matches.append((image_hash - reference_hash, platform))
    if not matches:
        return {"matched_platform": None, "distance": None, "cnn_score": 0.0, "stage": "phash"}
    distance, platform = min(matches)
    return {
        "matched_platform": platform if distance < threshold else None,
        "distance": distance,
        "cnn_score": 95.0 if distance < threshold else 0.0,
        "stage": "phash",
    }