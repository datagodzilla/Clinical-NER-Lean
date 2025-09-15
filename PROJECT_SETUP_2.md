PROJECT_SETUP_2.md - Detailed Setup Addendum

This addendum contains full copy-paste commands, transfer steps, manifest verification, and troubleshooting for both Unix and Windows.

1) Goals and constraints
- Offline-only inference. No external calls at runtime.
- One-time online step to download models with `src/download_models.py`.
- Portability: create a portable zip including `models/` and repo files; target Windows Conda environment `raredis-nlp-py312`.

2) Folder layout (root of project)
- `run_ner.py` - main runner.
- `src/` - utilities and download scripts.
- `app/` - streamlit app.
- `models/` - local model snapshots after running downloader.
- `data/` - input files.
- `output/` - outputs.
- `logs/` - logs and metrics.
- `tests/` - test cases.

3) One-time model download (online machine)

Prereqs:
- Python 3.10+ (3.12 recommended) and `pip`.
- Install dependencies for downloader:

```bash
python -m pip install --upgrade pip
pip install huggingface-hub
```

Download models (example starter set):

```bash
cd /path/to/bio-ner-lean
python src/download_models.py --models \
  alvaroalon2/biobert_diseases_ner \
  alvaroalon2/biobert_genetic_ner \
  alvaroalon2/biobert_chemical_ner
```

Optional: supply a file `models_to_download.txt` listing model ids, one per line, and run:

```bash
python src/download_models.py --models-file models_to_download.txt
```

After downloads complete you will have `models/` populated and `models/manifest.json` created.

3.5) Preparing local model folders

After downloading snapshots with `src/download_models.py`, run `src/prepare_local_models.py` to map HF repo snapshots into the layout used by this project (e.g., `models/Disease`, `models/Gene`, `models/Chemical`).

Example:

```bash
python src/prepare_local_models.py --mapping \
  alvaroalon2/biobert_diseases_ner:Disease \
  alvaroalon2/biobert_genetic_ner:Gene \
  alvaroalon2/biobert_chemical_ner:Chemical
```

This copies tokenizer/model/config files into `models/Disease`, `models/Gene`, etc., and updates `models/manifest.json`.

4) Prepare portable package (zip) on the online machine

```bash
cd /path/to/bio-ner-lean
zip -r bio-ner-lean-portable.zip run_ner.py src app requirements.txt environment.yml models/ README.md PROJECT_SETUP.md PROJECT_SETUP_2.md
```

Copy `bio-ner-lean-portable.zip` to the target Windows machine.

5) Unpack and setup on Windows (PowerShell)

```powershell
# Unzip
Expand-Archive -Path bio-ner-lean-portable.zip -DestinationPath .\bio-ner-lean
cd .\bio-ner-lean

# Create conda env
conda env create -f environment.yml
conda activate raredis-nlp-py312

# Install any pip extras from requirements (if needed)
pip install -r requirements.txt

Update `requirements.txt` includes `transformers`, `tokenizers`, `streamlit`, and `pytest` for convenience. If installing on Windows, prefer creating a Conda env from `environment.yml` then installing `pip` extras:

```powershell
conda env create -f environment.yml
conda activate raredis-nlp-py312
pip install -r requirements.txt
```

Config file:

- `src/config.py` contains default paths and a `DEFAULT_MODEL_MAPPING` for convenience. Adjust if your Windows paths differ.
```

6) Verify manifest and model presence (Windows PowerShell)

```powershell
Get-ChildItem -Recurse models | Measure-Object -Property Length -Sum
Get-Content models\manifest.json
```

7) Running the annotator offline (Windows)

The annotator runs with locally prepared models only. It loads models from `src.config.MODELS_DIR` using local files only. If the mapped model folders exist (for example `models/Disease`), the script will use them; otherwise it falls back to the lightweight dictionary+heuristic annotator.

```powershell
python run_ner.py --input data\input.xlsx --output output\output.xlsx
```

8) Running Streamlit offline (Windows)

```powershell
streamlit run app/streamlit_app.py
# Open http://localhost:8501
```

9) Logs and metrics
- Runtime logs are written to `logs/run.log` by `src/logging_utils.py`.
- Metrics can be appended via `src/logging_utils.log_metrics()` which writes `logs/metrics.json` (newline-delimited records).

10) Tests and `run_all_tests.py`
- Run tests and capture logs:

```bash
python scripts/run_all_tests.py
# Output in logs/tests_output.log
```

11) Troubleshooting
- Download failures: re-run `src/download_models.py` with `--retries 5` and check network/firewall.
- Model load errors in offline mode: ensure `models/` contains expected files and `manifest.json` lists model id; transformers/AutoTokenizer/AutoModel can be invoked with local paths.
-- Model load errors in offline mode: ensure `models/` contains expected files and `manifest.json` lists model id; transformers/AutoTokenizer/AutoModel can be invoked with local paths.

12) Verification checklist
- [ ] `models/manifest.json` exists and lists downloaded models
- [ ] `models/` folder transferred to target machine
- [ ] Conda env `raredis-nlp-py312` created and activated
- [ ] `python run_ner.py` executes and writes `output/output.xlsx`
- [ ] Streamlit app loads and runs on `localhost`


If you want, I can now run the downloader here for the three starter models and produce the local `models/manifest.json` and a `models.zip`. Confirm and I will proceed. If you'd like different models, list them now.