"""Prepare local models for this project's local model layout.

This script maps downloaded Hugging Face snapshots (in `models/`) into the local layout
used by this project (for example `models/Disease`, `models/Gene`, `models/Chemical`).

Usage example:

        python src/prepare_local_models.py --mapping \
            alvaroalon2/biobert_diseases_ner:Disease \
            alvaroalon2/biobert_genetic_ner:Gene \
            alvaroalon2/biobert_chemical_ner:Chemical

Or use a mapping file with lines `repo_id:TargetFolder`.

The script will find the downloaded snapshot (folder named `repo__id`), then copy model files
(tokenizer files, config, pytorch_model.bin) into `models/TargetFolder/` so the project can load them locally with `local_files_only=True`.
"""
from pathlib import Path
import shutil
import argparse
import json


def find_snapshot_dir(models_root: Path, repo_id: str):
    candidate = models_root / repo_id.replace('/', '__')
    if candidate.exists():
        return candidate
    # attempt case-insensitive search
    for p in models_root.iterdir():
        if p.is_dir() and p.name.lower() == repo_id.replace('/', '__').lower():
            return p
    return None


def copy_model_files(src: Path, dst: Path):
    dst.mkdir(parents=True, exist_ok=True)
    # Copy typical HF files if present
    patterns = ['pytorch_model.bin', 'tf_model.h5', 'config.json', 'tokenizer.json', 'tokenizer_config.json', 'vocab.txt', 'merges.txt', 'special_tokens_map.json']
    copied = []
    for pat in patterns:
        for f in src.rglob(pat):
            destf = dst / f.name
            shutil.copy2(f, destf)
            copied.append(str(destf))
    # If nothing matched, copy everything (safe fallback)
    if not copied:
        for f in src.iterdir():
            if f.is_file():
                shutil.copy2(f, dst / f.name)
                copied.append(str(dst / f.name))
    return copied


def safe_rmtree(p: Path):
    try:
        shutil.rmtree(p)
        return True
    except Exception as e:
        print(f'Warning: could not remove {p}: {e}')
        return False


def parse_mappings(args_list):
    mappings = []
    for item in args_list:
        if ':' in item:
            repo, target = item.split(':', 1)
            mappings.append((repo.strip(), target.strip()))
    return mappings


def main():
    parser = argparse.ArgumentParser(description='Prepare local HF snapshots for bionlp processor layout')
    parser.add_argument('--mapping', nargs='*', help='Mappings like repo_id:TargetFolder')
    parser.add_argument('--mapping-file', help='File with mappings, one per line repo_id:TargetFolder')
    parser.add_argument('--models-root', default=str(Path(__file__).parent.parent / 'models'), help='Root folder where HF snapshots were downloaded')
    parser.add_argument('--cleanup', action='store_true', help='Remove source HF snapshot directories after preparing target folders')
    args = parser.parse_args()

    mappings = []
    if args.mapping:
        mappings.extend(parse_mappings(args.mapping))
    if args.mapping_file:
        for line in Path(args.mapping_file).read_text(encoding='utf-8').splitlines():
            if line.strip() and ':' in line:
                mappings.append(tuple(x.strip() for x in line.split(':', 1)))

    if not mappings:
        print('No mappings supplied. Use --mapping or --mapping-file')
        return

    models_root = Path(args.models_root)
    for repo_id, target in mappings:
        src = find_snapshot_dir(models_root, repo_id)
        if not src:
            print(f'Could not find snapshot for {repo_id} under {models_root}')
            continue
        dst = models_root / target
        copied = copy_model_files(src, dst)
        print(f'Prepared model for {repo_id} -> {dst} ({len(copied)} files copied)')
        if args.cleanup:
            removed = safe_rmtree(src)
            print(f'Removed source snapshot {src}: {removed}')

    # update manifest
    manifest_path = models_root / 'manifest.json'
    try:
        manifest = json.loads(manifest_path.read_text(encoding='utf-8'))
    except Exception:
        manifest = {'created_at': None, 'models': []}

    # Rebuild manifest from actual directories under models_root
    manifest['models'] = []
    for p in sorted(models_root.iterdir()):
        if p.is_dir():
            files = list(p.rglob('*'))
            size = sum(f.stat().st_size for f in files if f.is_file())
            manifest['models'].append({'id': p.name, 'path': str(p.relative_to(models_root)), 'files': len(files), 'size_bytes': size})

    # Record mapping info
    manifest['mappings'] = [{'repo_id': repo_id, 'target': target} for repo_id, target in mappings]

    manifest_path.write_text(json.dumps(manifest, indent=2))
    print('Updated manifest at', manifest_path)


if __name__ == '__main__':
    main()
