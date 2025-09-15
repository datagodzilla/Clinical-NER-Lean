"""Robust Hugging Face model downloader for one-time offline caching.

Usage examples:

python download_models.py --models dmis-lab/biobert-base-cased-v1.1 alvaroalon2/biobert_diseases_ner
python download_models.py --models-file models_to_download.txt --dest ../models

The script downloads model repositories (model files + tokenizer) into `models/`.
It writes a `manifest.json` describing downloaded models for later validation.

Note: This script must be run on a machine with internet access. Transfer the
`models/` folder to the offline host (instructions in PROJECT_SETUP.md).
"""

import argparse
import json
import time
from pathlib import Path
from huggingface_hub import snapshot_download


def download_model(repo_id: str, dest: Path, retries: int = 3, retry_delay: int = 5) -> Path:
    model_dir_name = repo_id.replace('/', '__')
    local_dir = dest / model_dir_name
    local_dir.mkdir(parents=True, exist_ok=True)
    attempt = 0
    while attempt < retries:
        try:
            print(f'[{time.strftime("%Y-%m-%d %H:%M:%S")}] Downloading {repo_id} -> {local_dir}')
            # snapshot_download with local_dir will place the repo files in that folder
            path = snapshot_download(repo_id=repo_id, local_dir=str(local_dir), local_dir_use_symlinks=False)
            print(f'Download finished: {repo_id} -> {path}')
            return Path(path)
        except Exception as e:
            attempt += 1
            print(f'Error downloading {repo_id} (attempt {attempt}/{retries}): {e}')
            if attempt < retries:
                print(f'Waiting {retry_delay}s before retry...')
                time.sleep(retry_delay)
            else:
                raise
    # If we exit loop unexpectedly, raise
    raise RuntimeError(f'Failed to download {repo_id} after {retries} attempts')


def write_manifest(dest: Path, models_info: list):
    manifest = {
        'created_at': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()),
        'models': models_info,
    }
    with open(dest / 'manifest.json', 'w', encoding='utf-8') as f:
        json.dump(manifest, f, indent=2)


def parse_models_file(path: Path):
    models = []
    with open(path, encoding='utf-8') as f:
        for line in f:
            s = line.strip()
            if s and not s.startswith('#'):
                models.append(s)
    return models


def main():
    parser = argparse.ArgumentParser(description='Download HF model repos into a local models/ folder for offline use')
    parser.add_argument('--models', nargs='*', help='Model repo ids (space separated)')
    parser.add_argument('--models-file', help='Path to file with one model id per line')
    parser.add_argument('--dest', default=str(Path(__file__).parent.parent / 'models'), help='Destination models folder')
    parser.add_argument('--retries', type=int, default=3, help='Download retries per model')
    args = parser.parse_args()

    dest = Path(args.dest)
    dest.mkdir(parents=True, exist_ok=True)
    model_ids = []
    if args.models:
        model_ids.extend(args.models)
    if args.models_file:
        model_ids.extend(parse_models_file(Path(args.models_file)))

    if not model_ids:
        print('No models specified. Use --models or --models-file')
        return

    models_info = []
    for mid in model_ids:
        try:
            p = download_model(mid, dest, retries=args.retries)
            # compute simple metadata
            files = list(p.rglob('*'))
            size = sum(f.stat().st_size for f in files if f.is_file())
            models_info.append({'id': mid, 'path': str(p.relative_to(dest)), 'files': len(files), 'size_bytes': size})
        except Exception as e:
            print(f'Failed to download {mid}: {e}')

    write_manifest(dest, models_info)
    print('All done. Created manifest.json in', dest)


if __name__ == '__main__':
    main()
