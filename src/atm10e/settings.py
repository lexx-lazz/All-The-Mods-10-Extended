"""Machine-specific paths, read from config/settings.toml (git-ignored)."""
import os
import tomllib

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PACK = os.path.join(ROOT, "pack")
REFERENCE = os.path.join(ROOT, "reference")
DIST = os.path.join(ROOT, "dist")


def load():
    path = os.path.join(ROOT, "config", "settings.toml")
    if not os.path.exists(path):
        raise SystemExit("config/settings.toml is missing - copy config/settings.example.toml and fill it in.")
    with open(path, "rb") as f:
        s = tomllib.load(f)
    s["sources"] = {
        "ATM10": os.path.join(s["instances_dir"], s["atm10_instance"]),
        "Aeronautics": os.path.join(s["instances_dir"], s["aeronautics_instance"]),
        "AllTheMons": os.path.join(s["instances_dir"], s["allthemons_instance"]),
    }
    return s
