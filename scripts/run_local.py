"""Run the main application and clinic directory on separate local origins."""
from __future__ import annotations

import multiprocessing
import os
import signal
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def serve_main() -> None:
    import uvicorn
    uvicorn.run("law_guide.main:app", host="127.0.0.1", port=8000, reload=False, log_level="info")


def serve_clinic() -> None:
    import uvicorn
    uvicorn.run("clinic_finder.main:app", host="127.0.0.1", port=8001, reload=False, log_level="info")


def main() -> int:
    os.chdir(ROOT)
    processes = [
        multiprocessing.Process(target=serve_main, name="law-guide-ontario"),
        multiprocessing.Process(target=serve_clinic, name="clinic-finder-peer"),
    ]
    for process in processes:
        process.start()
    print("Law Guide Ontario:             http://127.0.0.1:8000", flush=True)
    print("Ontario Community Legal Clinics: http://127.0.0.1:8001", flush=True)
    print("Press Ctrl+C to stop both services.", flush=True)
    try:
        while all(process.is_alive() for process in processes):
            time.sleep(0.5)
        return next((process.exitcode or 1 for process in processes if not process.is_alive()), 1)
    except KeyboardInterrupt:
        return 0
    finally:
        for process in processes:
            if process.is_alive():
                process.terminate()
        for process in processes:
            process.join(timeout=5)
            if process.is_alive():
                process.kill()
                process.join(timeout=2)


if __name__ == "__main__":
    raise SystemExit(main())
