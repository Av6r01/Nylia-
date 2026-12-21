from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import yaml

BOT_DIR = Path(__file__).resolve().parents[1]
CONFIG_PATH = BOT_DIR / "config.yml"
LANG_DIR = BOT_DIR / "lang"
INSTRUCTIONS_DIR = BOT_DIR / "instructions"

try:
    with CONFIG_PATH.open("r", encoding="utf-8") as config_file:
        config: dict[str, Any] = yaml.safe_load(config_file) or {}
except FileNotFoundError as exc:
    raise RuntimeError(f"Required bot configuration file is missing: {CONFIG_PATH}") from exc

current_language_code = str(config.get("LANGUAGE", "en")).strip() or "en"
valid_language_codes = sorted(
    path.name.split(".")[1]
    for path in LANG_DIR.glob("lang.*.json")
    if path.is_file() and len(path.name.split(".")) >= 3
)


def load_current_language() -> dict:
    language_file = LANG_DIR / f"lang.{current_language_code}.json"
    if not language_file.is_file():
        fallback = LANG_DIR / "lang.en.json"
        if not fallback.is_file():
            raise RuntimeError(
                f"Language file '{language_file}' is missing and no English fallback exists."
            )
        language_file = fallback
    with language_file.open("r", encoding="utf-8") as lang_file:
        return json.load(lang_file)


def load_instructions() -> dict:
    instructions: dict[str, str] = {}
    if not INSTRUCTIONS_DIR.is_dir():
        return instructions
    for file_path in INSTRUCTIONS_DIR.glob("*.txt"):
        with file_path.open("r", encoding="utf-8") as file:
            instructions[file_path.stem] = file.read()
    return instructions


def load_active_channels() -> dict:
    channels_file = BOT_DIR / "channels.json"
    if not channels_file.is_file():
        return {}
    try:
        with channels_file.open("r", encoding="utf-8") as file:
            data = json.load(file)
        return data if isinstance(data, dict) else {}
    except (OSError, json.JSONDecodeError):
        return {}
