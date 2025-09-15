"""Logging utilities to write timestamped logs and metrics to `logs/`.
Provides a small wrapper around Python logging with rotation.
"""
import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path
import json

LOG_DIR = Path(__file__).parent.parent / 'logs'
LOG_DIR.mkdir(parents=True, exist_ok=True)

def get_logger(name='bio_ner', filename='run.log'):
    logger = logging.getLogger(name)
    logger.setLevel(logging.DEBUG)
    if not logger.handlers:
        fh = RotatingFileHandler(LOG_DIR / filename, maxBytes=10_000_00, backupCount=5)
        fmt = logging.Formatter('%(asctime)s %(levelname)s %(name)s - %(message)s')
        fh.setFormatter(fmt)
        logger.addHandler(fh)
    return logger


def log_metrics(metrics: dict, filename='metrics.json'):
    p = LOG_DIR / filename
    data = {'timestamp': __import__('datetime').datetime.utcnow().isoformat() + 'Z', 'metrics': metrics}
    with open(p, 'a', encoding='utf-8') as f:
        f.write(json.dumps(data) + "\n")
