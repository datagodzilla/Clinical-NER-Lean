bio-ner-lean

Lightweight offline NER for Disease and Gene entities.

Usage:

- Prepare an `input.xlsx` file with a column named `text` containing documents to annotate.
- Place `resources/diseases.txt` and `resources/genes.txt` alongside `run_ner.py` (these are provided).
- Run locally (offline):

```bash
python run_ner.py --input input.xlsx --output output.xlsx --resources resources
```

Output:

- The script writes `output.xlsx` with two sheets: `input` (original rows) and `annotations` (flat list of found entities).

Notes:

- This package is designed to run fully offline using local resources only.
- The NER is intentionally lightweight (dictionary + simple uppercase token heuristic). Replace with a local model if you need higher accuracy.

Offline installation:

- Install dependencies from `requirements.txt` on a machine with internet and then transfer the virtualenv, or use `pip download -r requirements.txt` to fetch wheels for offline install.

Example (download wheels on a connected machine):

```bash
pip download -r requirements.txt -d /tmp/wheels
```

Then transfer `/tmp/wheels` and install with:

```bash
pip install --no-index --find-links /path/to/wheels -r requirements.txt
```

Model usage:

- This package runs exclusively with locally prepared models and resources. It does not use or depend on the original `bionlp` package.
- Ensure `models/` contains the mapped model folders (for example `models/Disease` and `models/Gene`) prepared with the included `src/prepare_local_models.py` tool. The script loads models from `src.config.MODELS_DIR` using `local_files_only=True`.
 
Example:

```bash
python run_ner.py --input input.xlsx --output output.xlsx --resources resources
```
