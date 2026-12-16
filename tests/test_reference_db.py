import asyncio
import pickle

import numpy as np

from training.build_reference_db import build_reference_db


def test_reference_builder_persists_phash_and_embedding(tmp_path):
    platforms = tmp_path / "platforms.json"
    platforms.write_text('[{"name":"Test","url":"https://test.local"}]', encoding="utf-8")
    output = tmp_path / "references.pkl"

    async def capture(_url):
        return b"screenshot"

    class FakeEmbedder:
        def embed(self, _screenshot):
            return np.asarray([0.1, 0.2])

    def fake_hash(_screenshot):
        return "abcd"

    import training.build_reference_db as builder

    original_hash = builder._hash
    builder._hash = fake_hash
    try:
        references = asyncio.run(build_reference_db(platforms, output, embedder=FakeEmbedder(), capture=capture))
    finally:
        builder._hash = original_hash

    with output.open("rb") as handle:
        saved = pickle.load(handle)
    assert references == saved
    assert saved["Test"]["phash"] == "abcd"
    assert saved["Test"]["embedding"] == [0.1, 0.2]