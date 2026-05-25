import json
import os


def load_plc_config() -> list[dict]:
    raw = os.getenv("PLC_CONFIG", "[]")

    plcs = json.loads(raw)

    for plc in plcs:
        plc.setdefault("level_addr", 100)
        plc.setdefault("level_pct_addr", 101)
        plc.setdefault("min_level_addr", 1024)
        plc.setdefault("max_level_addr", 1025)

    return plcs