"""Configuration loader for paths, validation rules, and database settings."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import yaml


PROJECT_ROOT = Path(__file__).resolve().parent.parent


def load_settings(config_path: Path | None = None) -> dict[str, Any]:
    """Load YAML project settings and resolve relative paths against project root."""
    cfg_file = config_path or (PROJECT_ROOT / "config" / "settings.yaml")
    with cfg_file.open("r", encoding="utf-8") as f:
        settings = yaml.safe_load(f)

    resolved_paths: dict[str, Path] = {}
    for key, rel_path in settings.get("paths", {}).items():
        resolved_paths[key] = (PROJECT_ROOT / rel_path).resolve()
    settings["resolved_paths"] = resolved_paths
    settings["project_root"] = PROJECT_ROOT
    return settings


def load_db_env(env_path: Path | None = None) -> dict[str, str]:
    """Load Oracle connection parameters from env vars or config/db_config.env."""
    env_file = env_path or (PROJECT_ROOT / "config" / "db_config.env")
    loaded: dict[str, str] = {}
    if env_file.exists():
        for raw_line in env_file.read_text(encoding="utf-8").splitlines():
            line = raw_line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            loaded[key.strip()] = value.strip()

    return {
        "ORACLE_USER": os.environ.get("ORACLE_USER", loaded.get("ORACLE_USER", "")),
        "ORACLE_PASSWORD": os.environ.get("ORACLE_PASSWORD", loaded.get("ORACLE_PASSWORD", "")),
        "ORACLE_DSN": os.environ.get("ORACLE_DSN", loaded.get("ORACLE_DSN", "")),
        "DB_MODE": os.environ.get("DB_MODE", loaded.get("DB_MODE", "auto")),
    }

