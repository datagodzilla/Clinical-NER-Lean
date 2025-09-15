import sys
from pathlib import Path
from src.config import MODELS_DIR, DEFAULT_MODEL_MAPPING


def test_models_exist():
    assert MODELS_DIR.exists(), f"MODELS_DIR does not exist: {MODELS_DIR}"
    for repo, target in DEFAULT_MODEL_MAPPING.items():
        p = MODELS_DIR / target
        assert p.exists() and p.is_dir(), f"Model folder missing: {p}"
        # check for at least one of common model files
        candidates = ['pytorch_model.bin', 'tf_model.h5', 'config.json', 'tokenizer.json', 'vocab.txt']
        found = any((p / c).exists() for c in candidates)
        assert found, f"No model files found in {p}; expected one of {candidates}"
