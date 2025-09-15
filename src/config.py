"""Configuration file for bio-ner-lean.
Adjust these paths as needed for Windows/Unix installations.
"""
from pathlib import Path

ROOT = Path(__file__).parent.parent
MODELS_DIR = ROOT / 'models'
DATA_DIR = ROOT / 'data'
OUTPUT_DIR = ROOT / 'output'
LOGS_DIR = ROOT / 'logs'

# Mapping from HF repo ids to target local folder names (for prepare_local_models)
DEFAULT_MODEL_MAPPING = {
    'alvaroalon2/biobert_diseases_ner': 'Disease',
    'alvaroalon2/biobert_genetic_ner': 'Gene',
    'alvaroalon2/biobert_chemical_ner': 'Chemical',
}
