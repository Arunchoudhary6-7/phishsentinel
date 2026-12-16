import asyncio
import json
import pickle
from pathlib import Path

from app.layers.layer2_cnn.phash_filter import _hash
from app.layers.layer2_cnn.screenshot import capture_screenshot
from app.layers.layer2_cnn.visual_similarity import EfficientNetEmbedder


async def build_reference_db(platforms_path, output_path, *, embedder=None, capture=capture_screenshot):
    platforms = json.loads(Path(platforms_path).read_text(encoding="utf-8"))
    embedder = embedder or EfficientNetEmbedder()
    references = {}
    for platform in platforms:
        screenshot = await capture(platform["url"])
        if screenshot is None:
            continue
        references[platform["name"]] = {
            "url": platform["url"],
            "phash": str(_hash(screenshot)),
            "embedding": embedder.embed(screenshot).tolist(),
        }
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("wb") as handle:
        pickle.dump(references, handle)
    return references


def main():
    import argparse

    parser = argparse.ArgumentParser(description="Build trusted visual fingerprints")
    parser.add_argument("platforms", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    references = asyncio.run(build_reference_db(args.platforms, args.output))
    print(f"saved_references={len(references)} output={args.output}")


if __name__ == "__main__":
    main()