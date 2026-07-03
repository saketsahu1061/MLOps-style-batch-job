# ML/MLOps Batch Job Execution Pipeline

```markdown
A minimal, production-ready batch simulation job that parses financial time-series data, computes technical rolling metrics, generates trading signals, and exports performance logs alongside deterministic, machine-readable execution metrics.

## Setup & Prerequisites
Ensure you have Python 3.9+ installed along with `pip` or a running Docker Desktop environment.

Install the required third-party libraries locally via:
```bash
pip install -r requirements.txt

```

---

## Local Run Instructions

Execute the pipeline with your dataset and configuration parameters using the required CLI format below:

```bash
python run.py \
  --input "data.csv" \
  --config config.yaml \
  --output metrics.json \
  --log-file run.log

```

---

## Docker Build & Run Commands

To package, run, and guarantee isolated execution with reproducible results, use the commands below:

### 1. Build the Docker Image

```bash
docker build -t mlops-task .

```

### 2. Run the Docker Container (Standard Output)

Run the container directly to print the final validation metrics payload directly to `stdout`:

```bash
docker run --rm mlops-task

```

### 3. Generate Local Output Artifacts

To capture and persist the generated `metrics.json` and `run.log` files back onto your local host machine using a volume mount, run:

```bash
docker run --rm -v "$(pwd)":/app mlops-task

```

*(Note: If you are running on Windows Command Prompt instead of PowerShell/Terminal, replace `$(pwd)` with `%cd%`)*

---

## Output Schemas

### Example Success Output (`metrics.json`)

```json
{
  "version": "v1",
  "rows_processed": 10000,
  "metric": "signal_rate",
  "value": 0.499,
  "latency_ms": 127,
  "seed": 42,
  "status": "success"
}

```

### Example Error Output (`metrics.json`)

```json
{
  "version": "v1",
  "status": "error",
  "error_message": "The required column 'close' is missing from the dataset."
}

```

```

```
