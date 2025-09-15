PROJECT_SETUP.md

This document outlines project setup, packaging, download, testing, and deployment steps for the `bio-ner-lean` offline NER package.

Sections:
1. Goals and constraints
2. Folder layout
3. Offline model download (one-time)
4. Conda environment setup (Windows/Unix)
5. Running the annotator
6. Streamlit app (offline)
7. Logging and monitoring
8. Testing and `run_all_tests.py`
9. Packaging for portability (zip or move)
10. Git and version control

Detailed steps (summary):

3. Offline model download (one-time)

- On a machine with internet access, install `huggingface-hub` and run `src/download_models.py` specifying model repo IDs or a file with model IDs. Example:

```bash
python src/download_models.py --models alvaroalon2/biobert_diseases_ner alvaroalon2/biobert_chemical_ner alvaroalon2/biobert_genetic_ner
```

- This creates a `models/` folder with each repository snapshot and a `manifest.json` describing downloaded models.

- Transfer the entire `models/` folder to the offline host. Recommended steps for portability to Windows:

	- On macOS/Linux: create a zip of the `models/` folder:

		```bash
		cd bio-ner-lean
		zip -r models.zip models/
		```

	- Copy `models.zip` to Windows and unzip into the project root so that `bio-ner-lean/models/` exists.

	- Verify `manifest.json` is present: `type models\manifest.json` (Windows CMD) or `Get-Content models\manifest.json` (PowerShell).

4. Conda environment setup

- Create environment (Windows):

```powershell
conda env create -f environment.yml
conda activate raredis-nlp-py312
```

On macOS/Linux:

```bash
conda env create -f environment.yml
conda activate raredis-nlp-py312
```

5. Running the annotator (offline)

The annotator runs only with locally prepared models/resources and does not depend on the original `bionlp` package. Use the included `src/prepare_local_models.py` to prepare and map HF snapshots into `models/` (for example `models/Disease` and `models/Gene`).

Run the annotator (uses local models if present, otherwise falls back to the lightweight dictionary+heuristic annotator):

```bash
python run_ner.py --input input.xlsx --output output.xlsx --resources resources
```

9. Packaging for portability

- After verifying everything works locally, create a zip including code, `models/`, and `environment.yml` (not the virtualenv itself):

```bash
zip -r bio-ner-lean-portable.zip run_ner.py src app requirements.txt environment.yml models/ README.md PROJECT_SETUP.md
```

Transfer `bio-ner-lean-portable.zip` to the target machine and unzip. Then create the conda environment and run the scripts offline.

This file is the high-level overview. Full, copy-paste commands, PowerShell examples, manifest verification, and troubleshooting are in `PROJECT_SETUP_2.md` (detailed addendum).
