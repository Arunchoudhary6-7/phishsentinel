# PhishSentinel - Run Instructions

These instructions are for Windows PowerShell from the project root:

```powershell
Set-Location "C:\Users\TUF DASH 15\Desktop\phishsentinel"
```

## 1. Create a virtual environment

Run this once with the installed global Python 3.14:

```powershell
py -3.14 -m venv .venv
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
```

Every new terminal session needs the activation command again:

```powershell
Set-Location "C:\Users\TUF DASH 15\Desktop\phishsentinel"
.\.venv\Scripts\Activate.ps1
```

When the environment is active, PowerShell shows `(.venv)` at the start of the prompt.

## 2. Install the backend dependencies

Install the dependencies needed for the current Flask API, database, feature extraction, testing, and Layer 1 model:

```powershell
python -m pip install Flask==3.0.3 Flask-Limiter==3.7.0 Flask-SQLAlchemy==3.1.1 Flask-Cors==4.0.1 SQLAlchemy==2.0.32 aiohttp==3.9.5 beautifulsoup4==4.12.3 lxml==5.3.0 xgboost==2.1.1 scikit-learn==1.5.1 shap==0.45.1 joblib==1.4.2 numpy==1.26.4 pytest==8.3.2 pytest-asyncio==0.23.8
```

The full dependency file is also available:

```powershell
python -m pip install -r requirements.txt
```

For EfficientNetB0 and Layer 2 reference generation on native Windows, the Python 3.14-compatible TensorFlow release candidate is pinned in `requirements.txt`:

```powershell
python -m pip install tensorflow==2.22.0rc0
```

The full file includes heavier components such as TensorFlow, Celery, and Playwright. TensorFlow 2.17.0 is not published for Python 3.14; use Python 3.12 in a separate environment if the release-candidate build is unsuitable.

## 3. Run the tests

```powershell
python -m pytest -q
```

A healthy current checkout should report all tests passing.

## 4. Start the API and testing dashboard

```powershell
python -m flask --app run:app run --host 127.0.0.1 --port 5000
```

Keep this terminal open. Open the dashboard at:

```text
http://127.0.0.1:5000/
```

If port 5000 is occupied by an older server, use port 5001 instead:

```powershell
python -m flask --app run:app run --host 127.0.0.1 --port 5001
```

Useful endpoints:

```text
http://127.0.0.1:5000/health
http://127.0.0.1:5000/stats
http://127.0.0.1:5000/history
```

Stop the server with `Ctrl+C`.

## 5. Test the API from a second PowerShell terminal

```powershell
Set-Location "C:\Users\TUF DASH 15\Desktop\phishsentinel"
.\.venv\Scripts\Activate.ps1
Invoke-RestMethod http://127.0.0.1:5000/health
```

Inspect the 22 URL features:

```powershell
Invoke-RestMethod http://127.0.0.1:5000/features `
  -Method Post `
  -ContentType "application/json" `
  -Body '{"url":"http://paypa1-secure.xyz/login"}'
```

Scan a URL with the trained Layer 1 model:

```powershell
Invoke-RestMethod http://127.0.0.1:5000/scan `
  -Method Post `
  -ContentType "application/json" `
  -Body '{"url":"https://www.google.com"}'
```

## 6. Dataset and model files

The extracted PhiUSIIL file should be here:

```text
training\datasets\PhiUSIIL_Phishing_URL_Dataset.csv
```

The prepared feature file and trained model are generated here:

```text
training\datasets\phiusiil_layer1_features.csv
models\xgboost_calibrated.pkl
```

The ZIP archives are optional after extraction.

To regenerate the prepared feature file:

```powershell
python -c "from training.prepare_phiusiil import prepare_phiusiil; print(prepare_phiusiil('training/datasets/PhiUSIIL_Phishing_URL_Dataset.csv', 'training/datasets/phiusiil_layer1_features.csv'))"
```

To retrain the Layer 1 model:

```powershell
python -c "from training.train_layer1 import train_from_csv; print(train_from_csv('training/datasets/phiusiil_layer1_features.csv', 'models/xgboost_calibrated.pkl')[1])"
```

## 7. GPU check

After activating `.venv`, check the NVIDIA driver with:

```powershell
nvidia-smi
```

Do not install a separate CUDA toolkit yet. The RTX 3050 will be configured deliberately for Layer 2 after the backend setup is confirmed.

## Troubleshooting

### PowerShell blocks activation

Run this in the same terminal, then activate again:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
```

### Port 5000 is already in use

Use another port:

```powershell
python -m flask --app run:app run --host 127.0.0.1 --port 5001
```

Then open `http://127.0.0.1:5001/`.

### `/scan` says `MODEL_UNAVAILABLE`

Confirm that this file exists:

```text
models\xgboost_calibrated.pkl
```

Restart the Flask server after adding or replacing the model.

### Check runtime readiness

```powershell
Invoke-RestMethod http://127.0.0.1:5000/runtime
```

This reports TensorFlow availability, visible devices, Layer 1 model readiness, and Layer 2 reference readiness. Native Windows TensorFlow currently uses CPU; WSL2 is required for the planned CUDA TensorFlow path.

## GPU/CUDA recommendation

The RTX 3050 is a viable accelerator for EfficientNetB0 inference, but it will not speed up Playwright navigation or screenshot capture. The current native Windows environment reports only `CPU:0` to TensorFlow. For CUDA acceleration:

1. Install WSL2 with `wsl --install` and restart Windows.
2. Install a Linux distribution and the NVIDIA CUDA support for WSL.
3. Create a separate Linux virtual environment and install a compatible TensorFlow build there.
4. Verify with `python -c "import tensorflow as tf; print(tf.config.list_physical_devices('GPU'))"`.

Because the GPU has 4 GB VRAM, use EfficientNet batch sizes of 1 to 4. Expect the largest latency improvement in CNN embedding, not screenshot capture.

### Verify the active Python interpreter

```powershell
python --version
python -c "import sys; print(sys.executable)"
```

The current verified native-Windows environment uses Python 3.14.8. The global Python version can remain 3.14 because all project commands use `.venv\Scripts\python.exe` after activation.

## 8. Inspect and flush the SQLite database

The database file is:

```text
instance\phishsentinel.db
```

Use the project `.venv` Python interpreter for all database commands. Stop Flask first when modifying or flushing the database.

### List tables, schemas, and row counts

```powershell
Set-Location "C:\Users\TUF DASH 15\Desktop\phishsentinel"
@'
import sqlite3

connection = sqlite3.connect("instance/phishsentinel.db")
tables = connection.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name").fetchall()
for (table_name,) in tables:
  print(f"\nTABLE: {table_name}")
  print("SCHEMA:", connection.execute(f'PRAGMA table_info("{table_name}")').fetchall())
  print("ROWS:", connection.execute(f'SELECT COUNT(*) FROM "{table_name}"').fetchone()[0])
connection.close()
'@ | .\.venv\Scripts\python.exe -
```

### View table data

```powershell
@'
import sqlite3

connection = sqlite3.connect("instance/phishsentinel.db")
for table_name in ["phishing_urls", "community_reports", "bot_detections", "scan_cache"]:
  print(f"\n--- {table_name} ---")
  cursor = connection.execute(f'SELECT * FROM "{table_name}" ORDER BY 1 DESC LIMIT 50')
  print([column[0] for column in cursor.description])
  for row in cursor.fetchall():
    print(row)
connection.close()
'@ | .\.venv\Scripts\python.exe -
```

### View only threat records

```powershell
@'
import sqlite3

connection = sqlite3.connect("instance/phishsentinel.db")
for row in connection.execute("SELECT id, url, verdict, confidence_tier, report_count, source, final_score FROM phishing_urls ORDER BY id DESC"):
  print(row)
connection.close()
'@ | .\.venv\Scripts\python.exe -
```

### Clear one URL's scan cache

```powershell
@'
import sqlite3

url = "https://www.youtube.com/"
connection = sqlite3.connect("instance/phishsentinel.db")
import hashlib
url_hash = hashlib.sha256(url.strip().encode("utf-8")).hexdigest()
connection.execute("DELETE FROM scan_cache WHERE url_hash = ?", (url_hash,))
connection.commit()
print("cleared:", url, "rows:", connection.total_changes)
connection.close()
'@ | .\.venv\Scripts\python.exe -
```

### Flush all runtime database data

This removes reports, confirmed threats, bot detections, and scan cache. It does not remove model files or datasets.

```powershell
Set-Location "C:\Users\TUF DASH 15\Desktop\phishsentinel"
Copy-Item "instance\phishsentinel.db" "instance\phishsentinel.backup.db" -Force
@'
import sqlite3

connection = sqlite3.connect("instance/phishsentinel.db")
for table_name in ["community_reports", "bot_detections", "phishing_urls", "scan_cache"]:
  connection.execute(f'DELETE FROM "{table_name}"')
connection.commit()
connection.execute("VACUUM")
connection.close()
print("Database flushed. Backup: instance/phishsentinel.backup.db")
'@ | .\.venv\Scripts\python.exe -
```

Restart Flask after flushing. To restore the backup, stop Flask and run:

```powershell
Copy-Item "instance\phishsentinel.backup.db" "instance\phishsentinel.db" -Force
```

## 9. Run the repeatable scan-latency benchmark

The benchmark uses an isolated temporary SQLite database and does not modify
`instance\phishsentinel.db`. It measures the Flask `/scan` endpoint across
trusted, Layer 1 confidence-gated, forced-visual, and cache-hit paths.

```powershell
Set-Location "C:\Users\TUF DASH 15\Desktop\phishsentinel"
.\.venv\Scripts\python.exe benchmarks\scan_latency.py `
  --repeats 5 `
  --cache-repeats 5 `
  --output benchmarks\results\scan_latency_latest.json
```

The report includes min/mean/median/p95/max API latency, verdicts, visual
stages, processing paths, runtime readiness, and cache-hit validation.

## 10. Enable the optional Redis scan-cache front

SQLite remains the durable cache and Redis is an optional acceleration layer.
The application fails open to SQLite if Redis is not running or becomes
unavailable.

Start Redis with Docker:

```powershell
docker run --name phishsentinel-redis --publish 6379:6379 --detach redis:7-alpine
$env:REDIS_URL = "redis://127.0.0.1:6379/0"
python -m flask --app run:app run --host 127.0.0.1 --port 5000
```

Check `/runtime` and confirm `redis_cache_configured` is `true`. Stop and remove
the container when it is no longer needed:

```powershell
docker stop phishsentinel-redis
docker rm phishsentinel-redis
```

Certspotter fallback processing is available through the opt-in worker/job
factories and never starts an external polling loop during normal Flask app
startup.

## 11. Phase 7 offline audit and threshold study

From the repository root:

```powershell
.\.venv\Scripts\python.exe -m training.phase7
```

This audits the local PhiUSIIL raw/prepared data, trains a separate candidate
with domain-disjoint training/calibration/validation/test sets, and chooses
Layer 1 thresholds on validation only. It does not fetch websites, modify the
threat database, replace production models or apply thresholds. The report and
plot are written to `benchmarks/results/phase7/` (existing study outputs are
replaced on rerun). See the [checkpoint interpretation](benchmarks/results/phase7/README.md).

The 2026-12-30 candidate failed its test false-SAFE constraint; production stays
at 30/70. Full-fusion and temporal validation need independently labeled aligned
screenshot/context captures. The Layer 1 result must not be used as a shortcut
to claim full-pipeline validation. Do not change seeds or tune on the inspected
test set; use new held-out evidence for subsequent model selection.

## 12. Import and replay archived screenshot/context evidence

```powershell
.\.venv\Scripts\python.exe -m pip install -r training\requirements-snapshots.txt
.\.venv\Scripts\python.exe -m training.snapshot_corpus prepare
.\.venv\Scripts\python.exe -m training.snapshot_corpus replay
```

The first command installs the optional archive reader in the existing venv.
`prepare` downloads the pinned LNU-Phish full-snippet ZIP only when absent,
verifies the publisher SHA-256 and builds a provenance-recorded local corpus.
It excludes existing training/reference domains and duplicate screenshots.
If `corpus-v2` already exists, run `replay` alone; imports refuse to overwrite
an existing corpus. A different `--corpus` path creates a new immutable import.

`replay` uses saved screenshot bytes and parsed HTML with an isolated in-memory
database; it does not navigate the archived URLs or submit community reports.
Corpus assets stay under ignored `training/datasets/lnu_phish/`; reports and plots
are written under `benchmarks/results/phase7/`.

The current pilot is diagnostic only: URL schemes are missing for its benign
records, and forced visual results all fall in SUSPICIOUS. See the
[pilot interpretation](benchmarks/results/phase7/SNAPSHOT_PILOT.md). It does not
replace the need for verified inputs and a fresh independent final test cohort.
