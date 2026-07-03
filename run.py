import argparse
import io
import json
import logging
import os
import time
import numpy as np
import pandas as pd
import yaml

def main():
    # 1. Setup CLI Arguments
    parser = argparse.ArgumentParser(description="ML/MLOps Batch Job Execution Pipeline")
    parser.add_argument("--input", required=True, help="Path to input data.csv")
    parser.add_argument("--config", required=True, help="Path to config.yaml")
    parser.add_argument("--output", required=True, help="Path to write metrics.json")
    parser.add_argument("--log-file", required=True, help="Path to write run.log")
    args = parser.parse_args()

    # 2. Setup Logging Configuration (Includes Job Start Timestamp)
    logging.basicConfig(
        filename=args.log_file,
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S"
    )
    logging.info("--- Job Started ---")

    # Start pipeline latency clock
    start_time = time.perf_counter()
    
    # Fallback default metadata values for error state tracking
    config_version = "v1"
    config_seed = 42

    try:
        # 3. Load and Validate Configuration File
        if not os.path.exists(args.config):
            raise FileNotFoundError(f"Configuration file not found: {args.config}")
        
        with open(args.config, "r") as f:
            config = yaml.safe_load(f)
        
        # Verify required config items are available
        required_keys = ["seed", "window", "version"]
        for key in required_keys:
            if key not in config:
                raise ValueError(f"Missing required key in config: '{key}'")
        
        config_version = str(config["version"])
        config_seed = int(config["seed"])
        window = int(config["window"])
        
        # Set reproducibility seed
        np.random.seed(config_seed)
        logging.info(f"Config loaded + validated (seed: {config_seed} | window: {window} | version: '{config_version}')")

        # 4. Load and Validate Dataset
        if not os.path.exists(args.input):
            raise FileNotFoundError(f"Input data file not found: {args.input}")
            
        with open(args.input, "r", encoding="utf-8") as f:
            lines = [line.strip() for line in f if line.strip()]
            
        if not lines:
            raise ValueError(f"Input file {args.input} is empty.")

        # Strip full-row outer double-quotes wrapper if present
        if lines[0].startswith('"') and lines[0].endswith('"'):
            clean_lines = [line.strip('"').strip() for line in lines]
            df = pd.read_csv(io.StringIO("\n".join(clean_lines)))
        else:
            df = pd.read_csv(args.input)

        if 'close' not in df.columns:
            raise KeyError("The required column 'close' is missing from the dataset.")
            
        rows_processed = len(df)
        logging.info(f"Rows loaded: {rows_processed}")

        # 5. Data Processing Steps
        logging.info("Processing step started: computing rolling mean on close.")
        df['close'] = pd.to_numeric(df['close'], errors='coerce')
        df['rolling_mean_close'] = df['close'].rolling(window=window, min_periods=window).mean()
        
        # 6. Signal Generation Step
        logging.info("Processing step started: running close vs rolling mean binary signal generation.")
        df['signal'] = np.where(df['close'] > df['rolling_mean_close'], 1, 0)
        
        # Final calculations
        signal_rate = float(df['signal'].mean())
        end_time = time.perf_counter()
        latency_ms = int((end_time - start_time) * 1000)

        # Build metrics dictionary matching explicit success schema
        metrics = {
            "version": config_version,
            "rows_processed": rows_processed,
            "metric": "signal_rate",
            "value": round(signal_rate, 4),
            "latency_ms": latency_ms,
            "seed": config_seed,
            "status": "success"
        }

        # Save success metrics
        with open(args.output, "w") as f:
            json.dump(metrics, f, indent=2)
            
        # Log summary metrics and job resolution
        logging.info(f"Metrics summary: rows_processed={rows_processed}, signal_rate={round(signal_rate, 4)}, latency_ms={latency_ms}")
        print(json.dumps(metrics, indent=2))
        logging.info("Job ended | Status: success")

    except Exception as e:
        error_msg = str(e)
        # Logs the full system validation/execution traceback error details
        logging.error(f"Exception encountered / validation error: {error_msg}", exc_info=True)
        
        # Build metrics dictionary matching explicit error schema
        error_metrics = {
            "version": config_version,
            "status": "error",
            "error_message": error_msg
        }
        
        # Force file save tracking even on structural breaks
        try:
            with open(args.output, "w") as f:
                json.dump(error_metrics, f, indent=2)
        except Exception as write_err:
            logging.critical(f"Failed writing error json destination output: {str(write_err)}")
            
        print(json.dumps(error_metrics, indent=2))
        logging.info("Job ended | Status: error")
        exit(1)

if __name__ == "__main__":
    main()