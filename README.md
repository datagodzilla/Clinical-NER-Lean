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

Testing & CI
------------

This repository includes a simple test harness and a GitHub Actions workflow for unit tests.

- Run the local test suite:

```bash
python3 run_all_tests.py
```

- Enable integration tests (requires a running local Solr or use the runner to start Docker):

```bash
# point at the Solr URL if using the macOS host mapping
RUN_INTEGRATION=1 SOLR_URL=http://127.0.0.1:8984 python3 run_all_tests.py
```

- Let the tests manage Docker for you (requires `docker` CLI):

```bash
RUN_INTEGRATION=1 RUN_DOCKER=1 python3 run_all_tests.py
```

- CI: the included GitHub Actions workflow at `/.github/workflows/tests.yml` runs unit tests on push/PR. Integration tests are disabled in CI by default and should only be enabled on runners that support Docker.

Test logs are written to `logs/test_run.log`.
