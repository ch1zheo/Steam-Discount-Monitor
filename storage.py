import json
import os
import time
from typing import Optional, Union

STATE_FILE = "state.json"


def load_state(path: str = STATE_FILE) -> dict:
    if not os.path.exists(path):
        return {}

    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
    except (json.JSONDecodeError, OSError, UnicodeDecodeError) as e:
        print(f"[storage] Error loading {path}: {e}. Starting with empty state.")
        return {}

    if not isinstance(data, dict):
        print(f"[storage] Error: {path} does not contain an object. Starting with empty state.")
        return {}

    cleaned = {}
    for key, value in data.items():
        if not isinstance(value, dict):
            continue
        if not isinstance(value.get("regions"), dict):
            value["regions"] = {}
        cleaned[str(key)] = value
    return cleaned


def save_state(state: dict, path: str = STATE_FILE) -> None:
    data = {str(k): v for k, v in state.items() if isinstance(v, dict)}
    tmp_path = f"{path}.tmp"
    with open(tmp_path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    os.replace(tmp_path, path)


def set_discount(state: dict, appid: Union[int, str], region: str,
                 discount: int, name: str = "") -> None:
    appid_key = str(appid)
    entry = state.get(appid_key)
    if not isinstance(entry, dict):
        entry = {"regions": {}}
        state[appid_key] = entry

    regions = entry.get("regions")
    if not isinstance(regions, dict):
        regions = {}
        entry["regions"] = regions

    regions[region] = discount
    entry["last_seen"] = int(time.time())
    if name:
        entry["name"] = name


def remove_discount(state: dict, appid: Union[int, str], region: str) -> None:
    appid_key = str(appid)
    entry = state.get(appid_key)
    if not isinstance(entry, dict):
        return

    regions = entry.get("regions")
    if not isinstance(regions, dict):
        return

    regions.pop(region, None)
    if not regions:
        del state[appid_key]


def should_notify(state: dict, appid: Union[int, str], region: str, discount: int) -> bool:
    entry = state.get(str(appid))
    if not isinstance(entry, dict):
        return True

    regions = entry.get("regions")
    if not isinstance(regions, dict):
        return True

    return regions.get(region) != discount


def get_arbitrage(state: dict, appid: Union[int, str]) -> Optional[float]:
    entry = state.get(str(appid))
    if not isinstance(entry, dict):
        return None

    value = entry.get("arbitrage_percent")
    if not isinstance(value, (int, float)):
        return None
    return value


def set_arbitrage(state: dict, appid: Union[int, str], percent: float) -> None:
    appid_key = str(appid)
    entry = state.get(appid_key)
    if not isinstance(entry, dict):
        entry = {"regions": {}}
        state[appid_key] = entry
    entry["arbitrage_percent"] = percent
