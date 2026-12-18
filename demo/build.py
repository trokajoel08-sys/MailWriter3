"""Prepara la demo di MailWriter3 che gira nel browser (Pyodide).

Uso:
    python demo/build.py --out <cartella> --site-packages <site-packages di un venv Python 3.14>

Il venv deve avere i pacchetti puri che Pyodide non include (vedi VENDORED);
gli altri (FastAPI, SQLAlchemy, Pydantic, ...) arrivano dal CDN di Pyodide.
Gli asset Tabler devono già essere in app/static/vendor (docker/vendor-assets.sh).
"""

from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEMO = ROOT / "demo"

# Pacchetti puri Python assenti dalla distribuzione Pyodide: vengono scritti nel file system virtuale
VENDORED = [
    "python_multipart",
    "multipart",
    "itsdangerous",
    "email_validator",
    "pyotp",
    "openpyxl",
    "et_xmlfile",
    "pydantic_settings",
    "dotenv",
]

VENDORED_DISTRIBUTIONS = [
    "python_multipart",
    "itsdangerous",
    "email_validator",
    "pyotp",
    "openpyxl",
    "et_xmlfile",
    "pydantic_settings",
    "python_dotenv",
]


def collect(base: Path, prefix: str, bundle: dict[str, str], suffixes: tuple[str, ...] | None = None) -> None:
    for path in sorted(base.rglob("*")):
        if not path.is_file() or "__pycache__" in path.parts:
            continue
        if suffixes and path.suffix not in suffixes:
            continue
        bundle[f"{prefix}/{path.relative_to(base).as_posix()}"] = path.read_text(encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--site-packages", required=True, type=Path)
    args = parser.parse_args()
    out: Path = args.out

    if not (ROOT / "app/static/vendor/tabler").exists():
        raise SystemExit("Manca app/static/vendor: esegui prima docker/vendor-assets.sh")

    bundle: dict[str, str] = {}
    for path in sorted((ROOT / "app").rglob("*")):
        rel = path.relative_to(ROOT)
        if not path.is_file() or "__pycache__" in rel.parts or rel.parts[1] == "static":
            continue
        bundle[rel.as_posix()] = path.read_text(encoding="utf-8")
    bundle["boot.py"] = (DEMO / "boot.py").read_text(encoding="utf-8")
    for name in VENDORED:
        source = args.site_packages / name
        if not source.is_dir():
            raise SystemExit(f"Pacchetto mancante nel venv: {name}")
        collect(source, name, bundle, suffixes=(".py",))
    # metadati dei pacchetti: alcune librerie ne leggono la versione con importlib.metadata
    for dist in VENDORED_DISTRIBUTIONS:
        found = sorted(args.site_packages.glob(f"{dist}-*.dist-info"))
        if not found:
            raise SystemExit(f"Metadati mancanti nel venv: {dist}")
        for meta in ("METADATA", "top_level.txt"):
            if (found[0] / meta).exists():
                bundle[f"{found[0].name}/{meta}"] = (found[0] / meta).read_text(encoding="utf-8")

    out.mkdir(parents=True, exist_ok=True)
    (out / "bundle.json").write_text(json.dumps(bundle), encoding="utf-8")
    shutil.copyfile(DEMO / "demo.sql", out / "demo.sql")
    shutil.copyfile(DEMO / "index.html", out / "index.html")
    shutil.copyfile(DEMO / "shell.js", out / "shell.js")
    static = out / "static"
    for sub in ("css", "js", "img", "vendor"):
        if (static / sub).exists():
            shutil.rmtree(static / sub)
        shutil.copytree(ROOT / "app/static" / sub, static / sub)
    print(f"Demo pronta in {out} ({len(bundle)} file Python e template)")


if __name__ == "__main__":
    main()
