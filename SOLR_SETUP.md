If you need, I can add `scripts/make_offline_bundle.sh` and `scripts/restore_offline_bundle.sh` to automate fetching, packaging, and restoring all artifacts for an offline host.

Scripts Overview & Step-by-step (detailed)
-----------------------------------------

This section documents the specific scripts you recently added or improved (`make_offline_bundle.sh`, `download_data.sh`, `restore_offline_bundle.sh`), describes their flags and behavior, and gives concrete examples for builder and offline-host workflows.

1) `scripts/make_offline_bundle.sh` — create an offline bundle
- Purpose: produce a single transportable archive (`bio-ner-offline-bundle.tar.gz`) that contains the ML `models/`, prepared Solr JSONs, helpful Solr helper scripts, and environment manifests so an offline host can restore and run the annotator without network access.
- Location: `scripts/make_offline_bundle.sh` (run from repo root).
- Key features added:
  - `--verify` flag: when provided the script computes SHA256 checksums for each included file and saves them as `offline_bundle/SHA256SUMS`.
  - The script copies `SHA256SUMS` next to the produced tarball and creates a detached checksum file `bio-ner-offline-bundle.tar.gz.sha256` for the tarball itself.
  - After producing the tarball the script verifies the tarball against the generated `.sha256` and exits non-zero on verification failure.
- What it includes by default:
  - `models/` (local model snapshots prepared with `prepare_local_models.py`)
  - `vendor/solr-builder/data_processing/data/` extracted JSONs (copied into `solr-data/` in the bundle)
  - `solr_backups/` (if present)
  - `environment.yml`, `requirements.txt`, `README.md`, `PROJECT_SETUP.md`
  - helper scripts from `vendor/solr-builder` (`create_schemas.sh`, `index_docs.sh`, `README.md`)
- Example usage (builder machine):

```bash
# prepare models (example)
python3 prepare_local_models.py --models alvaroalon2/biobert_diseases_ner alvaroalon2/biobert_genetic_ner --dest models

# ensure solr JSONs are present (see download_data.sh below)
cd vendor/solr-builder && ./download_data.sh && cd ../../

# create the bundle and generate checksum artifacts
chmod +x scripts/make_offline_bundle.sh
./scripts/make_offline_bundle.sh --verify

# produced files:
#  - bio-ner-offline-bundle.tar.gz
#  - bio-ner-offline-bundle.tar.gz.sha256
#  - SHA256SUMS  (copied from offline_bundle/SHA256SUMS)
```

Why this matters: having file-level checksums plus a detached tarball checksum makes it safe to transfer the artifact to an offline host and verify integrity before restoring. It protects against network corruption and accidental tampering.

2) `vendor/solr-builder/download_data.sh` — fetch prepared Solr JSONs
- Purpose: download a pre-built `solr_data.tar.gz` (Google Drive) that contains JSON files used to populate Solr cores, and extract them into `vendor/solr-builder/data_processing/`.
- Location: `vendor/solr-builder/download_data.sh`.
- Key behavior and improvements:
  - Preferred download method: `gdown` (Python `gdown` package) when available — it understands Google Drive file ids.
  - Fallbacks: `wget` (with confirmation-token cookie handling) then `curl` (confirm-token trick) if `gdown` or `wget` are not present.
  - Optional checksum verification: if you set the `EXPECTED_SHA256` environment variable before running, or place a `solr_data.tar.gz.sha256` file in the same directory, the script will verify the downloaded archive's SHA256 and fail if it does not match.
- Example usage (builder machine):

```bash
cd vendor/solr-builder
pip install gdown   # optional but recommended
chmod +x download_data.sh
EXPECTED_SHA256="<hex-sha256>" ./download_data.sh

# or if you have a published checksum file placed here:
./download_data.sh

# extracted files will be placed under vendor/solr-builder/data_processing/data/
ls vendor/solr-builder/data_processing/data
```

Where the data come from: the script fetches a Google Drive-hosted archive identified by the file id `1V4PUIW2LN6QjMOANEEt46LMuM7ktDZg6`. The archive was prepared by the project maintainers and contains curated JSON files such as `data/Disease/diseases.json`, `data/Chemical/drugs.json`, `data/Genetic/genetic.json`, and `data/COVID/covid.json`.

Why this matters: the prebuilt JSONs ensure that the offline host can index the same term data the annotator expects without re-running the data-processing notebooks (which may fetch many remote sources). Using checksums reduces the risk of corrupted or partial downloads.

3) `scripts/restore_offline_bundle.sh` — conservative restore on offline hosts
- Purpose: safely unpack `bio-ner-offline-bundle.tar.gz` on an offline host and optionally index the data into a running local Solr instance.
- Location: `scripts/restore_offline_bundle.sh`.
- Key features added:
  - `--bundle PATH` — specify the bundle path (default `bio-ner-offline-bundle.tar.gz`).
  - `--force` — overwrite existing files during move (use with caution; by default files are not overwritten).
  - `--index` — after extracting and moving files, run `vendor/solr-builder/index_docs.sh` to push JSONs to local Solr cores (requires Solr running locally).
  - `--extract-only` — extract the bundle and copy files, but skip running the index step.
- Example usage (offline host):

```bash
# conservative unpack (will skip files already present)
chmod +x scripts/restore_offline_bundle.sh
./scripts/restore_offline_bundle.sh --bundle bio-ner-offline-bundle.tar.gz

# overwrite existing files and run indexing (requires Solr running)
./scripts/restore_offline_bundle.sh --bundle bio-ner-offline-bundle.tar.gz --force --index

# extract only and inspect
./scripts/restore_offline_bundle.sh --bundle bio-ner-offline-bundle.tar.gz --extract-only
```

Where data are placed on the offline host
- The restore script extracts the bundle to a temporary directory and then moves top-level folders (e.g. `models/`, `solr-data/`, `solr-builder/`, `environment.yml`) into the repository root. Solr JSONs are expected to be available under `vendor/solr-builder/data_processing/data/` or under `solr-data/data/` depending on how the bundle was constructed. The restore script will not blindly overwrite files unless `--force` is used.

Significance of this approach
- Reproducibility: builder machines prepare and validate artifacts; offline hosts simply restore and run, ensuring the same term data and models are used across environments.
- Integrity: checksums produced by the bundler and verified by the builder reduce the risk of corrupted bundles being deployed.
- Safety: the restore script's conservative defaults (skip existing files) prevent accidental overwrites on production systems.

Recommended end-to-end builder workflow (summary)
1. On a networked builder machine:
   - Prepare `models/` using `prepare_local_models.py` or your preferred method.
   - `cd vendor/solr-builder && ./download_data.sh` to get Solr JSONs.
   - `cd ../..` and run `./scripts/make_offline_bundle.sh --verify` to create the bundle and checksum artifacts.
2. Transfer `bio-ner-offline-bundle.tar.gz` and `bio-ner-offline-bundle.tar.gz.sha256` to the offline host (USB, scp, or private transfer).
3. On the offline host:
   - Verify the tarball: `sha256sum -c bio-ner-offline-bundle.tar.gz.sha256`.
   - Run `./scripts/restore_offline_bundle.sh --bundle bio-ner-offline-bundle.tar.gz --force --index` (if you want to overwrite and index).

If you want I can also:
- Add a `--verify` option to `vendor/solr-builder/download_data.sh` so downloads are automatically validated when `solr_data.tar.gz.sha256` is present.
- Compute and commit canonical checksum files to the repo (e.g. `solr_data.tar.gz.sha256`) if you want a known-good published checksum for builders to use.

macOS Docker note
-----------------

On macOS Docker Desktop the supplied `docker-compose.yml` in `vendor/solr-builder` maps host port `8984` to the Solr container's `8983` port to reduce the chance of conflicts with an existing local Solr or other services. When running the helper scripts from this repo on macOS, set `SOLR_URL` to the host-mapped endpoint before running the scripts. Example:

```bash
cd vendor/solr-builder
export SOLR_URL='http://127.0.0.1:8984'
./create_schemas.sh
./index_docs.sh
```

Both `create_schemas.sh` and `index_docs.sh` respect the `SOLR_URL` environment variable.

Builder: create offline bundle (concrete commands)

The following sequence is a copy-pasteable set of commands to run on a networked "builder" machine to fetch the prepared Solr JSONs, package models and Solr data, and produce `bio-ner-offline-bundle.tar.gz`.

Prerequisites on the builder machine

- Git clone this repository and `cd` into the project root.
- Install one of the downloader tools: `gdown` (preferred) or `wget`. The scripts fall back to `curl` but `gdown` handles Google Drive ids reliably.

Install helpers (example, Python env + gdown):

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
pip install gdown  # optional but recommended for Google Drive downloads
# or on macOS: brew install wget
```

Step 1 — Download the prepared Solr JSONs

```bash
cd vendor/solr-builder
# make the downloader executable and run it
chmod +x download_data.sh
./download_data.sh

# verify the extracted files exist (example)
ls -R data_processing/data || ls -R data_processing
```

Notes:
- If `./download_data.sh` fails with an HTML file (small size) or an "unrecognized archive format", install `gdown` and re-run the script. The script prefers `gdown`, then `wget`, then `curl`.
- Do NOT run commands with Markdown-style bracketed links (e.g. `chmod +x [download_data.sh](...)`) — that produces shell errors like "zsh: unknown file attribute: h". Use the literal filename:

```bash
chmod +x download_data.sh && ./download_data.sh
```

Step 2 — Prepare models and any environment manifests

```bash
# from repo root
cd ../../
# ensure models directory is populated (example)
python3 prepare_local_models.py --models alvaroalon2/biobert_diseases_ner alvaroalon2/biobert_genetic_ner --dest models
```

Step 3 — Build the offline bundle

The repo contains `scripts/make_offline_bundle.sh` which packages `models/`, the `vendor/solr-builder` helper scripts and the extracted Solr JSONs into a single tarball.

```bash
chmod +x scripts/make_offline_bundle.sh
./scripts/make_offline_bundle.sh

# confirm bundle created
ls -lh bio-ner-offline-bundle.tar.gz

# quick peek at bundle contents
tar -tf bio-ner-offline-bundle.tar.gz | head -n 40
```

Troubleshooting and verification
- If the bundle does not contain Solr JSONs, check `vendor/solr-builder/data_processing/data/` exists and contains `data/Disease`, `data/Chemical`, etc.
- If `download_data.sh` returns a small HTML file instead of an archive, install `gdown` (`pip install gdown`) and re-run; alternatively manually download the `solr_data.tar.gz` using a browser and place it in `vendor/solr-builder/` before running the downloader/extraction commands.
- To verify the offline bundle contains both `models/` and the Solr data, use `tar -tf bio-ner-offline-bundle.tar.gz | grep -E "models/|data/"`.

Restore on the offline host
- Transfer `bio-ner-offline-bundle.tar.gz` to the offline machine, unpack it and follow the "Offline host — restore and run" steps earlier in this document. Consider adding `scripts/restore_offline_bundle.sh` to fully automate unpack+restore; I can create that script upon request.

Restore (automated) — example usage

```bash
# conservative restore (skips files that already exist)
chmod +x scripts/restore_offline_bundle.sh
./scripts/restore_offline_bundle.sh --bundle bio-ner-offline-bundle.tar.gz

# force overwrite extracted files and also run indexing (requires local Solr running)
./scripts/restore_offline_bundle.sh --bundle bio-ner-offline-bundle.tar.gz --force --index

# extract only (do not run indexing)
./scripts/restore_offline_bundle.sh --bundle bio-ner-offline-bundle.tar.gz --extract-only
```

Testing and Continuous Integration
----------------------------------

This repository includes a lightweight test harness and integration tests to validate the offline Solr workflow.

- Test runner: `run_all_tests.py` (project root)
  - By default runs unit-style checks and will skip test modules that fail to import optional heavy dependencies.
  - Logs are written to `logs/test_run.log` and are also streamed to the console.

- Environment flags:
  - `RUN_INTEGRATION=1` — enable integration tests that query a running Solr instance. Example:

```bash
RUN_INTEGRATION=1 SOLR_URL=http://127.0.0.1:8984 python3 run_all_tests.py
```

  - `RUN_DOCKER=1` — when used together with `RUN_INTEGRATION=1` the integration tests will attempt to start the supplied docker-compose stack for you using the compose file at `vendor/solr-builder/docker-compose.yml`. Example:

```bash
RUN_INTEGRATION=1 RUN_DOCKER=1 python3 run_all_tests.py
```

    - Note: `RUN_DOCKER=1` requires a working `docker` CLI and permissions to start containers. The test harness will run `docker compose -f vendor/solr-builder/docker-compose.yml up -d`, wait for Solr to be ready (60s timeout), run verification queries, and then `down` the compose stack during teardown.

- SKIP_IMPORT_ERRORS: by default the runner sets `SKIP_IMPORT_ERRORS=1` to avoid failing the test run due to optional dependencies that may not be installed in every environment. To run strict imports, export `SKIP_IMPORT_ERRORS=0`.

- CI: a GitHub Actions workflow `/.github/workflows/tests.yml` is included and runs the unit test path on push and pull requests. Integration tests are disabled in the workflow by default; enable them only on runners that support Docker and where you control the execution environment (self-hosted or special CI runners).

Best practices for running tests
--------------------------------

- Local quick-check (no Docker):

```bash
python3 run_all_tests.py
```

- Full integration (let tests start Docker for you):

```bash
# ensure docker is installed and running (desktop or engine), then:
RUN_INTEGRATION=1 RUN_DOCKER=1 python3 run_all_tests.py
```

- If you run on macOS and use the repo's `vendor/solr-builder/docker-compose.yml`, set `SOLR_URL=http://127.0.0.1:8984` when invoking tests (the compose maps host port `8984` to container `8983`).

Where logs go
-------------

- The test runner writes `logs/test_run.log` with timestamps and environment context. Use this log when diagnosing flaky integration tests or container startup issues.


About `bio-ner-offline-bundle.tar.gz` (origin and contents)

- Where it comes from: this bundle is created on a networked "builder" machine by running `scripts/make_offline_bundle.sh`. The builder fetches the prepared Solr JSONs (Google Drive file id `1V4PUIW2LN6QjMOANEEt46LMuM7ktDZg6`) using `vendor/solr-builder/download_data.sh`, packages `models/`, the `vendor/solr-builder` helper scripts and the extracted Solr JSONs (under `solr-data/`), and includes `environment.yml` and `requirements.txt` to allow recreating the environment.
- What it contains: top-level entries typically include `models/`, `solr-data/` (the extracted JSONs under `solr-data/data/*`), `solr-builder/` (helper scripts), `environment.yml`, and `requirements.txt`.
- Where the bundle is unpacked during restore: the restore script extracts the bundle into a temporary directory and moves the top-level folders into the repository root (skipping existing files unless `--force` is used). The Solr JSONs end up under `vendor/solr-builder/data_processing/data/` or `solr-data/data/` depending on the bundle layout.

Verification example (quick local check)

After creating or receiving the bundle you can quickly verify one of the Solr JSON files to confirm the expected structure:

```bash
# extract a single file to a temp dir and show a snippet
TMPDIR=$(mktemp -d)
tar -xzf bio-ner-offline-bundle.tar.gz -C "$TMPDIR"
head -n 40 "$TMPDIR/solr-data/data/Disease/diseases.json" | sed -n '1,200p'
rm -rf "$TMPDIR"
```

If the `head` output shows JSON objects or an array of documents with fields like `id`, `label`, `synonyms`, and `source`, the Solr data looks valid for indexing.

Bundle integrity and checksums

When building the offline bundle you can request automatic checksum generation with:

```bash
./scripts/make_offline_bundle.sh --verify
```

This produces two artifacts alongside the `bio-ner-offline-bundle.tar.gz`:

- `SHA256SUMS` — a list of checksums for the files included inside the bundle (copied from `offline_bundle/SHA256SUMS`).
- `bio-ner-offline-bundle.tar.gz.sha256` — a detached SHA256 checksum for the tarball itself.

To verify after downloading the bundle on any machine:

```bash
# verify the tarball matches the detached sha
sha256sum -c bio-ner-offline-bundle.tar.gz.sha256

# optionally inspect the included files list and verify the files inside the unpacked archive
tar -xzf bio-ner-offline-bundle.tar.gz -C /tmp/offline_check
cd /tmp/offline_check
sha256sum -c SHA256SUMS
```

If any checksum fails, do not trust the bundle — re-download from the builder machine or contact the artifact owner.
Additional: Automated install notes (Docker / Podman / Solr)
-------------------------------------------------------

If you want a single script to bootstrap the environment (install container runtime, install Solr, and initialize cores), the repo includes helper scripts in `scripts/` and a conservative installer flow. The scripts are safe by default and only perform system changes if explicitly confirmed with `--yes`.
1) Install Docker Desktop (macOS) via Homebrew (recommended):

```bash
# install Docker Desktop via Homebrew cask
brew install --cask docker
```
2) Install Podman (lightweight alternative):

```bash
# install podman and podman-compose
brew install podman podman-compose
```
3) Install Solr locally (no containers):

```bash
# download and extract Solr 8.x (example 8.11.2)
curl -OL https://downloads.apache.org/lucene/solr/8.11.2/solr-8.11.2.tgz
```
4) Use the repo's installer scripts (conservative)

- `scripts/install_runtime.sh` — prints or installs Docker Desktop (macOS) or suggests Podman. Run with `--yes` to perform the install.
- `scripts/install_solr.sh` — downloads/extracts Solr into `vendor/solr` and creates helper start/create scripts. Run with `--yes` to perform download/extract.
- `scripts/run_local_solr_setup.sh` — orchestrates the full flow. New flags:
  - `--install-runtime` — request runtime installer (use with `--yes` to actually install)
  - `--install-solr` — request Solr installer (use with `--yes`)
  - `--skip-compose` — skip starting docker/podman compose and run builder steps only
  - `--download` — fetch data used to populate Solr cores

5) Windows notes

- The supplied shell scripts are POSIX shell scripts (macOS/Linux). For fully automated Windows installs produce a PowerShell script that:
  - Installs Docker Desktop (msi/click-to-install) or uses WSL2 + Docker, or installs Podman for Windows
  - Downloads and extracts Solr or runs Docker compose
  - Invokes `create_schemas.sh` (converted to PowerShell or run under WSL)

If you'd like, I can add a `scripts/bootstrap.ps1` to perform similar steps on Windows and a small launcher that picks the right script for the OS.
# Solr Local (Offline) Setup and Integration

Date: 2025-09-15

This document summarizes how Solr is used by the project, how normalized results are retrieved and presented, and step-by-step instructions to create a fully local/offline Solr installation suitable for production use. It consolidates information from `README_bio-ner.md` and the repository Solr helpers located under `Solr/`.

Goals
- Run a local Solr instance with the required cores for Diseases, Chemicals, Genetics (and optionally COVID) entirely offline.
- Populate local Solr cores with the same term data used by the online service so normalization works without network access.
- Configure the annotator/service to use the local Solr endpoint (no remote calls).
- Provide reproducible steps (Docker and non-Docker options), verification and maintenance notes.

Overview: how normalization works
- The NER pipeline detects entity mentions in text. For each detected mention the normalization step performs a lookup against a Solr core (an inverted index) to find candidate canonical terms and IDs.
- Normalized results appear as a table per entity class (Disease/Chemical/Genetic) in the web UI and in the pipeline output. The table contains:
  - the matched canonical label
  - one or more IDs (source authority ids)
  - a relevance score or match confidence (from Solr query score)
  - optional fields such as synonyms, ontology links, and additional metadata
- Implementation notes: the legacy repo uses `pysolr` to query Solr. The Solr endpoint defaults to `http://librairy.linkeddata.es/solr/` in the public setup, but is configurable via environment variable (commonly `SOLR_URL` or similar) and falls back to `http://localhost:8983/solr/` when not provided.

Where the Solr scripts live
- Top-level Solr helpers: `bio-ner/Solr/` (also `lean-ner-gene-disease/Solr/`). Key scripts:
  - `docker-compose.yml` — brings up a Solr 8 container.
  - `create_schemas.sh` — creates the cores and uploads schema/config.
  - `download_data.sh` — fetches the pre-built term files used to populate the cores.
  - `index_docs.sh` — indexes the downloaded data into the cores (uses `pysolr` or curl depending on the script).
  - `data_processing/` — notebooks and helper scripts used to generate the core data (Mesh, COVID resources, etc.).

High-level options for local/offline deployment
- Option A — Docker (recommended for repeatable installs):
  - Use `docker-compose` to run a Solr 8 instance locally. This is the simplest and most reproducible approach on Linux/macOS/Windows (with Docker Desktop).
  - Pros: Encapsulates Solr runtime, easy startup/shutdown, matches the repo docs.
  - Cons: Requires Docker installed on the host.

- Option B — System install of Solr (no Docker):
  - Install Solr 8.x directly on the host (download from Apache Solr), then run the commands in `create_schemas.sh` manually (or adapt them).
  - Pros: No Docker dependency; might be preferred for constrained environments.
  - Cons: More manual setup and service supervision required.

Can the databases be loaded locally for offline setup?
- Yes. The repo provides `download_data.sh` and `index_docs.sh` which prepare the required term files and index them into local Solr cores. The usual flow is:
  1. Run `download_data.sh` to retrieve prepared dumps (this requires network access once).
  2. Transfer the resulting `data/` directory to the offline host.
  3. On the offline host, run `index_docs.sh` to push documents into the local Solr cores.
- The `models/manifest.json` pattern used for ML models can be mirrored for Solr data: create a zip of the prepared Solr data and unpack on the production host.

Does Solr need to run in Docker for offline use only?
- No — Docker is recommended but not required. For offline production use, the key requirements are:
  - Solr must be reachable from the annotator as a local HTTP endpoint (e.g. `http://127.0.0.1:8983/solr/`).
  - Cores must be created and populated with the same schema the annotator expects. The `create_schemas.sh` script configures schema and should be run once.
- Docker simplifies distribution: prepare a Docker image that already contains the cores and data, so production servers only need Docker to run the image offline.

Making sure normalization uses local Solr (resolving external URL to local)
- The code uses an environment variable for the Solr base URL. To force local-only operation:
  1. Ensure no code hardcodes the remote Solr URL. Update any references to use `os.getenv('SOLR_URL','http://localhost:8983/solr/')`.
  2. On the production host, set `SOLR_URL` to the local Solr address (example `export SOLR_URL='http://127.0.0.1:8983/solr/'`).
  3. Remove or disable any code paths that attempt to auto-download or reach out to the remote Solr host when a local host is configured.

Detailed step-by-step setup (Docker recommended)
Prerequisites (preparation machine with network access):
- Git clone the repo and ensure scripts are present. Verify you have Docker and docker-compose installed.

1) Start Solr with Docker
```bash
cd bio-ner/Solr
docker-compose up -d
# Wait a few seconds, then check Solr is up:
curl 'http://localhost:8983/solr/'
```

2) Create cores and upload schema
```bash
cd bio-ner/Solr
./create_schemas.sh
# This script typically calls the Solr API to create cores and push configsets.
```

3) Download or prepare term files
- If online during setup run:
```bash
./download_data.sh
# The script will download pre-processed term files into a data/ directory
```
- If preparing for offline deployment: run the above on a networked machine and copy `data/` to the offline server.

4) Index documents into Solr cores
```bash
./index_docs.sh
# or run the provided notebooks in data_processing/ to produce JSON/CSV then use curl/pysolr to index
```

5) Verify content
```bash
# List cores
curl 'http://localhost:8983/solr/admin/cores?action=STATUS&wt=json'

# Query a core (example for diseases):
curl 'http://localhost:8983/solr/bioner-diseases/select?q=cancer&wt=json&indent=true'
```

6) Configure the annotator/service to use local Solr
- Set the environment variable for your service (e.g. in systemd, docker run, or service wrapper):
```bash
export SOLR_URL='http://127.0.0.1:8983/solr/'
```
- Restart the annotator so it reads the new endpoint.

Non-Docker / Windows notes
- On Windows, you can run Docker Desktop and use the same docker-compose flow. Alternatively install Solr standalone (requires Java) and adapt `create_schemas.sh` commands accordingly (use `bin/solr` commands and curl to post config files).

How normalized results are returned to the pipeline/UI
- Typical flow:
  - The NER component returns mention spans and labels.
  - The normalizer constructs a Solr query for the appropriate core (e.g. `bioner-diseases`) using mention text and optional filters.
  - Solr returns candidate documents with ids and scores; the code selects the top N candidates.
  - The UI/JSON output constructs a table/array listing the canonical label, id(s), and score.

Where in this repo to find normalizer code
- Search for `pysolr` or `SOLR_URL` usage. The top-level `README_bio-ner.md` indicates the endpoint is provided via env var and that pysolr is a dependency. The `Solr/` scripts show how data is prepared and indexed.

Security and offline production considerations
- Firewall: ensure the Solr instance is bound to localhost or internal network only; do not expose the admin UI publicly.
- Authentication: Solr can be configured with basic auth or proxy auth if needed; in an internal offline deployment network-level isolation is usually sufficient.
- Backups: periodically export Solr indexes (use `bin/solr backup` or snapshot the cores) and keep `data/` dumps and `models/` zipped for redeployment.

Automating reproducible offline bundles (recommended)
- On a builder machine (with network):
  1. Run the Solr docker-compose and create cores.
  2. Run download_data.sh and index_docs.sh to fully populate cores.
  3. Stop Solr, then export cores or create a copy of the Solr data directory (`server/solr/<core>/data/index`) or use Solr backup API.
  4. Create an archive containing:
     - exported core data (or Solr backup)
     - `create_schemas.sh` and `index_docs.sh` scripts
     - `models/` folder for ML models and `models/models_manifest.json`
     - `environment.yml` and `requirements.txt`
  5. Deliver that archive to the offline production host and unpack it.

Minimal TODO checklist (local/offline production)
1. [ ] Choose deployment type: Docker image (recommended) or host Solr installation.
2. [ ] On a builder machine, run `docker-compose up` and `./create_schemas.sh` to create cores.
3. [ ] Run `./download_data.sh` and `./index_docs.sh` to populate cores; verify sample queries.
4. [ ] Export core data or snapshot with `bin/solr backup`.
5. [ ] Package Solr backup + `data/` + `models/` + `environment.yml` into a single artifact.
6. [ ] On production host, install Docker (or Solr), unpack artifact, restore Solr cores from backup or copy data directories.
7. [ ] Set `SOLR_URL` environment variable to the local Solr endpoint (e.g. `http://127.0.0.1:8983/solr/`).
8. [ ] Start the annotator service and test normalization end-to-end with sample inputs.
9. [ ] Schedule regular backups and define a restore playbook.

Appendix: useful commands and locations in this repo
- Solr scripts: `bio-ner/Solr/` and `lean-ner-gene-disease/Solr/`.
- Key scripts: `create_schemas.sh`, `download_data.sh`, `index_docs.sh`, and `docker-compose.yml`.
- Example local verification:
```bash
curl 'http://127.0.0.1:8983/solr/admin/cores?action=STATUS&wt=json'
curl 'http://127.0.0.1:8983/solr/bioner-diseases/select?q=diabetes&wt=json'
```

If you want, I can:
- Inspect `create_schemas.sh` and list exact core names and the schema files it uploads.
- Run `docker-compose up` and perform an end-to-end local index on this machine (requires Docker and network; I can do it if you confirm).
- Implement an automated script to build the offline package (Solr backup + models + environment) for distribution.

End-to-end test (start Solr, create cores, index JSONs, verify)
-----------------------------------------------------------

Note: The following commands must be run on a machine with Docker installed and running. The repository provides a `vendor/solr-builder/docker-compose.yml` that runs a Solr 8 instance suitable for indexing the prepared JSONs.

Prerequisites
- Docker Desktop (macOS) or Docker Engine (Linux) must be installed and available on `docker` CLI.
- The `vendor/solr-builder/data_processing/data/` directory must contain the prepared JSONs (run `./download_data.sh` on the builder or extract from the offline bundle).

Commands (copy-paste)

```bash
# start Solr using the provided compose file
cd vendor/solr-builder
docker compose up -d

# wait until Solr responds (polling)
until curl -s 'http://localhost:8983/solr/' >/dev/null; do
  echo "Waiting for Solr..."; sleep 2;
done
echo "Solr is up"

# create the cores and upload schema/configs
./create_schemas.sh

# index the prepared JSON documents into the cores
./index_docs.sh

# verify cores are populated (example queries)
curl 'http://localhost:8983/solr/admin/cores?action=STATUS&wt=json'
curl 'http://localhost:8983/solr/bioner-diseases/select?q=cancer&wt=json&indent=true'
curl 'http://localhost:8983/solr/bioner-drugs/select?q=aspirin&wt=json&indent=true'
```

Troubleshooting
- If `docker compose` is not found, install Docker Desktop (macOS) or the Docker Engine and CLI for your OS.
- If core creation fails, inspect Solr logs: `docker compose logs solr` or `docker logs <container-id>`.
- If indexing reports errors, ensure the JSON files exist under `vendor/solr-builder/data_processing/data/` and are valid JSON arrays of documents (see the `diseases.json` sample in this document).

Once indexing succeeds you can run the annotator locally with `SOLR_URL='http://127.0.0.1:8983/solr/'` to verify normalization end-to-end.

Automated end-to-end test wrapper
---------------------------------

For convenience the repository now includes `scripts/run_e2e_solr_test.sh` which automates the entire test flow on a machine with Docker:

- bring up Solr via `vendor/solr-builder/docker-compose.yml`
- wait for Solr to be available
- run `create_schemas.sh` to create cores and upload schema
- run `index_docs.sh` to post pre-built JSONs
- run sample queries and print a summary
- optionally tear down the Docker Compose services after the test

Usage (on Docker-enabled machine):

```bash
chmod +x scripts/run_e2e_solr_test.sh
./scripts/run_e2e_solr_test.sh           # runs test and tears down containers
./scripts/run_e2e_solr_test.sh --no-teardown  # leave containers running for inspection
./scripts/run_e2e_solr_test.sh --wait-seconds 3  # adjust wait time between readiness polls
```

Note: this script requires `docker` and `jq` to be installed on the host. If `jq` is not present the script will still run but printed JSON will be raw.

---
Document prepared from the repository's `README_bio-ner.md` and the `Solr/` helper scripts.

## Offline Rebuild Plan (step-by-step)

This section provides a concise, copy-paste plan to rebuild the full annotation + normalization infrastructure in this repository for completely offline operation. The workflow assumes you will prepare artifacts on a networked "builder" machine and then transfer a packaged archive to the offline/production host.

### 1) Builder machine (has network) — produce offline artifacts

```bash
# create a virtualenv and install requirements (builder machine only)
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# download models into models/ (example)
python3 prepare_local_models.py --models d4data/biomedical-ner-all alvaroalon2/biobert_diseases_ner alvaroalon2/biobert_genetic_ner --dest models

# start Solr (docker-compose provided under vendor/solr-builder)
cd vendor/solr-builder
docker-compose up -d
sleep 5
./create_schemas.sh
./download_data.sh
./index_docs.sh

# verify
curl 'http://127.0.0.1:8983/solr/bioner-diseases/select?q=diabetes&wt=json&indent=true'

# export backups or copy data dirs
mkdir -p solr_backups
curl "http://127.0.0.1:8983/solr/admin/collections?action=BACKUP&name=bioner_backup&collection=bioner-diseases&location=$(pwd)/solr_backups" -s

# prepare offline bundle
cd ../../
mkdir -p offline_bundle
cp -r models offline_bundle/models
cp -r vendor/solr-builder offline_bundle/solr-builder
cp -r solr_backups offline_bundle/solr_backups || true
cp environment.yml offline_bundle/
cp requirements.txt offline_bundle/
tar -czvf bio-ner-offline-bundle.tar.gz offline_bundle
```

Transfer `bio-ner-offline-bundle.tar.gz` to the offline host (USB, secure transfer, etc.).

### 2) Offline host — restore and run

```bash
# unpack bundle into project root
tar -xzvf bio-ner-offline-bundle.tar.gz
mv offline_bundle/* .

# (preferred) run Solr with Docker using provided compose file
cd vendor/solr-builder
docker-compose up -d

# (alternative) install Solr on host and restore backups
curl "http://127.0.0.1:8983/solr/admin/collections?action=RESTORE&name=bioner_backup&location=/path/to/solr_backups" -s

# set local Solr endpoint for annotator
export SOLR_URL='http://127.0.0.1:8983/solr/'

# run the NER pipeline (enhanced)
python3 run_ner_pipeline.py -i data/input_100texts.xlsx -o output/predictions_100texts_pipeline.xlsx --use-enhanced
```

### Notes
- Verify `src/config.py` `DEFAULT_MODEL_MAPPING` points to the local `models/` folder names.
- If normalization returns no candidates, ensure `vendor/solr-builder/index_docs.sh` ran successfully and the cores contain documents.
- Consider adding `scripts/make_offline_bundle.sh` and `scripts/restore_offline_bundle.sh` to automate these steps; I can prepare them if you want.

## About `download_data.sh`, `SOLR_URL`, and the `librairy` host

This section explains what `download_data.sh` fetches, where the Solr JSON files are sourced from, how the package uses `SOLR_URL`, and what connections to `librairy.linkeddata.es` are present in the repo.

### What `download_data.sh` does

- Location: `vendor/solr-builder/download_data.sh`
- Behavior: downloads a prepared archive (`solr_data.tar.gz`) and extracts it into `vendor/solr-builder/data_processing/`.
- Mechanism: uses `wget` with a Google Drive file id to fetch the archive. The script uses the standard Google Drive confirm-token trick to download a large file.
- Google Drive file id (as used in the script): `1V4PUIW2LN6QjMOANEEt46LMuM7ktDZg6`.
- Contents: the archive contains the JSON files used by `index_docs.sh`, e.g. `data/Disease/diseases.json`, `data/Chemical/drugs.json`, `data/Genetic/genetic.json`, and `data/COVID/covid.json`.

### Where the data originate and how they are used

- The JSON files are prepared by the project data-processing notebooks under `vendor/solr-builder/data_processing/` (these notebooks pull from authoritative sources, transform terms, and create the JSON documents used to populate Solr cores).
- `download_data.sh` simply fetches the packaged JSONs for convenience (so you do not have to re-run the notebooks). On a builder machine you run `download_data.sh` to obtain the JSONs, then run `index_docs.sh` to post them to your local Solr cores.

### What `SOLR_URL` points to in this project

- Default behavior in code: processors use `os.getenv('SOLR_URL','http://localhost:8983/solr/')` so if no environment variable is provided the code assumes a local Solr instance at `http://localhost:8983/solr/`.
- Web UI default: the Streamlit web UI (`app/bio_ner_streamlit_app.py`) sets `SOLR_URL` to `http://librairy.linkeddata.es/solr/` if no `SOLR_URL` is defined in the environment; this makes the shipped demo talk to the public Librairy-hosted Solr by default.
- Docker behavior: `docker-compose.local.yml` sets `SOLR_URL=http://solr:8983/solr/` for the webapp so that the container can reach the `solr` service by name.
- Entrypoint scripts and `Dockerfile.all-in-one` are configured to point to `http://127.0.0.1:8983/solr/` when running everything inside a single container.

### Does the project contact `librairy.linkeddata.es`? If so, why?

- Yes — the repo references `http://librairy.linkeddata.es/solr/` in documentation and the Streamlit UI defaults. This is an externally hosted, public Solr endpoint maintained by the Librairy project that contains prebuilt `bioner-` cores and larger text corpora (e.g., CORD-19 derived collections).
- Purpose of the external endpoint:
  - Demo convenience: allows the web UI and examples to function without users installing and indexing local Solr cores.
  - Access to large pre-indexed corpora (CORD-19 paragraphs, COVID datasets) which are hosted by Librairy and are expensive to prepare locally.
- Important: the prepared Solr JSONs (`solr_data.tar.gz`) are NOT downloaded from `librairy.linkeddata.es` by `download_data.sh`. Instead, `download_data.sh` fetches a Google Drive archive with the prepared term files. `librairy.linkeddata.es` is a public runtime endpoint for live lookups and demos.

### Files and locations referencing `librairy` (for audit)

- `README_bio-ner.md` / README: documents the public Solr endpoint `http://librairy.linkeddata.es/solr/`.
- `app/bio_ner_streamlit_app.py`: sets `SOLR_URL` default to `http://librairy.linkeddata.es/solr/` and contains UI code that treats the Librairy-hosted endpoint specially.
- `bio-ner/CORD-19_annotation/*` notebooks and scripts: use `pysolr` to query Librairy-hosted collections such as `data/covid-paragraphs` and `cord19-paragraphs`.
- `docs/index.html` references `https://librairy.linkeddata.es/bio-ner/entities` for web visualizations.

### Summary and guidance

- For offline, secure operation: do not rely on the public `librairy` endpoint. Instead, run the builder flow to obtain `solr_data.tar.gz` (or re-run the notebook processing), index locally with `index_docs.sh`, and set `SOLR_URL='http://127.0.0.1:8983/solr/'` for your annotator.
- If you need, I can add `scripts/make_offline_bundle.sh` and `scripts/restore_offline_bundle.sh` to automate fetching, packaging, and restoring all artifacts for an offline host.

Docker troubleshooting and resolved issues
----------------------------------------

During an end-to-end run on macOS some common issues may appear; here are the problems encountered and the fixes that worked in a local test environment:

- Problem: Compose warning about `version:` being obsolete.
  - Fix: remove the `version:` key from `vendor/solr-builder/docker-compose.yml` to avoid the warning. The Compose V2 format no longer requires the top-level `version` field.

- Problem: Solr container logs show "Solr home directory /var/solr/data not found!" or errors like "cp: cannot create directory '/var/solr/data/...': Permission denied" during precreate-core.
  - Cause: On macOS the Docker named volumes are controlled by the VM and in-container `chown` operations can fail, causing permission problems for the Solr startup scripts that create cores.
  - Fix applied in this repo: switch the compose volume to a host bind mount `./solr-data:/var/solr/data`, create `vendor/solr-builder/solr-data` on the host and set `chmod 0777 vendor/solr-builder/solr-data` so the container can create core directories. Alternatively, use an init step in the container to `mkdir -p /var/solr/data && chown -R 8983:8983 /var/solr/data || true` before `precreate-core` runs.

- Problem: Scripts expecting Solr at `http://localhost:8983` when compose maps a different host port (e.g. `8984:8983`). Running `create_schemas.sh` or `index_docs.sh` failed to connect to `localhost:8983`.
  - Fix applied: both `create_schemas.sh` and `index_docs.sh` now respect the `SOLR_URL` environment variable, defaulting to `http://127.0.0.1:8983`. On macOS the recommended usage is:

```bash
cd vendor/solr-builder
export SOLR_URL='http://127.0.0.1:8984'
./create_schemas.sh
./index_docs.sh
```

After applying the fixes above and running the e2e flow (compose up → ensure directory write permissions → create schemas → index JSONs) the indexing succeeded in a local test. The resulting document counts (queried via Solr select with `rows=0`) were:

```json
{
  "bioner-diseases": 126573,
  "bioner-drugs": 344238,
  "bioner-genetic": 946584,
  "bioner-covid": 1404
}
```

These counts confirm the JSON files were accepted and indexed into their respective cores.
