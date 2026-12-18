"""Importa le impostazioni che MailWriter2 salvava su file (storage/config/*.json).

Uso nel container:  docker exec -it mailwriter3 /entrypoint.sh import-legacy /percorso/storage/config
"""

from __future__ import annotations

import asyncio
import json
import sys
from pathlib import Path

from app.core import db as database
from app.core.store import set_setting

FILES = {
    "default_clients.json": "acronis_default_clients",
    "proxmox_default_vms.json": "proxmox_default_vms",
}


async def run(folder: str) -> int:
    base = Path(folder)
    if not base.is_dir():
        print(f"Cartella non trovata: {base}", file=sys.stderr)
        return 1
    async with database.SessionLocal() as db:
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
            await set_setting(db, key, clean)
            print(f"- {filename}: {len(clean)} voci importate in {key}")
    return 0


async def main(folder: str) -> int:
    try:
        return await run(folder)
    finally:
        await database.engine.dispose()


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print(__doc__)
        sys.exit(2)
    sys.exit(asyncio.run(main(sys.argv[1])))
