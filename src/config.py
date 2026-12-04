"""Settings, raaste (paths) aur chaabiyan (secrets) load karna."""

import os
from pathlib import Path
from zoneinfo import ZoneInfo

import yaml

ROOT = Path(__file__).resolve().parent.parent
SETTINGS_FILE = ROOT / "settings.yaml"
STATE_FILE = ROOT / "state" / "history.json"
OUTPUT_DIR = ROOT / "output"
LOCAL_SECRETS = ROOT / "secrets.local.env"
TZ = ZoneInfo("Asia/Karachi")

DEFAULTS = {
    "dukaan_ka_naam": "",
    "whatsapp_number": "",
    "delivery": "📦 Poore Pakistan mein delivery",
    "banane_ke_din": "5-7",
    "photo_par_naam": True,
    "qisamein": [],
    "aam_hashtags": "#handmade #beadwork",
    "website": {},
}

WEBSITE_DEFAULTS = {
    "tagline": "Haath se bani, pyaar se piroi gayi",
    "about": "",
    "advance": "",
    "delivery_charges": "",
    "instagram": "",
    "facebook": "",
    "link": "",
}


def load_settings():
    data = yaml.safe_load(SETTINGS_FILE.read_text(encoding="utf-8")) or {}
    settings = {**DEFAULTS, **{k: v for k, v in data.items() if v is not None}}
    settings["dukaan_ka_naam"] = str(settings["dukaan_ka_naam"]).strip()
    settings["whatsapp_number"] = str(settings["whatsapp_number"]).strip()
    settings["qisamein"] = [q for q in settings["qisamein"] or [] if q and q.get("folder")]
    settings["banane_ke_din"] = str(settings["banane_ke_din"]).strip()
    site = {**WEBSITE_DEFAULTS, **{k: v for k, v in (settings["website"] or {}).items() if v is not None}}
    settings["website"] = {k: str(v).strip() for k, v in site.items()}
    return settings


def load_local_secrets():
    """Computer par test ke liye secrets.local.env se chaabiyan. GitHub par ye env se aati hain."""
    if not LOCAL_SECRETS.exists():
        return
    for line in LOCAL_SECRETS.read_text(encoding="utf-8-sig").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip('"'))


def secret(name, required=True):
    value = os.environ.get(name, "").strip()
    if required and not value:
        raise SystemExit(f"'{name}' nahi mila. GitHub Secrets (ya secrets.local.env) mein daalein.")
    if value and not value.startswith("{") and value.lower().endswith(".json"):
        path = Path(value) if Path(value).is_absolute() else ROOT / value
        if path.exists():  # computer par: JSON file ka raasta bhi chalega
            return path.read_text(encoding="utf-8")
        raise SystemExit(f"'{name}' wali file nahi mili: {path}. File 'keys' folder mein rakhein.")
    return value
