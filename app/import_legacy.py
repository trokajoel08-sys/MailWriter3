"""Importa le impostazioni salvate su file da MailWriter2 (storage/config/*.json).

Uso nel container:  docker exec -it mailwriter3 /entrypoint.sh import-legacy /percorso/storage/config
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

from app.app_settings import set_setting
from app.db import SessionLocal

FILES = {
    "default_clients.json": "acronis_default_clients",
    "proxmox_default_vms.json": "proxmox_default_vms",
}


def main(folder: str) -> int:
    base = Path(folder)
    if not base.is_dir():
        print(f"Cartella non trovata: {base}", file=sys.stderr)
        return 1
    with SessionLocal() as db:
        for filename, key in FILES.items():
            path = base / filename
            if not path.exists():
                print(f"- {filename}: assente, saltato")
                continue
            values = json.loads(path.read_text(encoding="utf-8"))
            if not isinstance(values, list):
                print(f"- {filename}: formato inatteso, saltato", file=sys.stderr)
                continue
            clean = [str(v).strip() for v in values if str(v).strip()]
            set_setting(db, key, clean)
            print(f"- {filename}: {len(clean)} voci importate in {key}")
    return 0


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print(__doc__)
        sys.exit(2)
    sys.exit(main(sys.argv[1]))
