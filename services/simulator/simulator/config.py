import os

API_URL = os.environ.get("SIMULATOR_API_URL", "http://localhost:8000")
TICK_HZ = float(os.environ.get("SIMULATOR_TICK_HZ", "2"))
TICK_INTERVAL = 1.0 / TICK_HZ
