import pytest
from pathlib import Path
from src.config import MODELS_DIR, DEFAULT_MODEL_MAPPING


def test_local_models_load():
    # skip if transformers not present
    transformers = pytest.importorskip('transformers')
    AutoTokenizer = transformers.AutoTokenizer
    AutoModelForTokenClassification = transformers.AutoModelForTokenClassification

    for repo_id, target in DEFAULT_MODEL_MAPPING.items():
        model_path = MODELS_DIR / target
        if not model_path.exists():
            pytest.skip(f'Model path missing, skipping load test: {model_path}')
        # attempt to load tokenizer and model from local files only
        tok = AutoTokenizer.from_pretrained(str(model_path), local_files_only=True)
        model = AutoModelForTokenClassification.from_pretrained(str(model_path), local_files_only=True)
        assert tok is not None
        assert model is not None
