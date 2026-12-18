"""Prepara la demo di MailWriter3 che gira nel browser (Pyodide).

Uso:
    python demo/build.py --out <cartella> --site-packages <site-packages di un venv Python 3.14> \
        --pyodide <cartella "pyodide" della distribuzione completa 314.0.8>

Tutto viene servito dalla cartella generata, senza CDN: il motore Pyodide e solo le librerie
che servono all'app (PACKAGES e le loro dipendenze). I pacchetti puri che Pyodide non include
(VENDORED) vengono presi dal venv. Gli asset Tabler devono già essere in app/static/vendor.
"""

from __future__ import annotations

import argparse
import base64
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
    "pyotp",
    "pydantic_settings",
    "dotenv",
]

VENDORED_DISTRIBUTIONS = [
    "python_multipart",
    "itsdangerous",
    "pyotp",
    "pydantic_settings",
    "python_dotenv",
]

# Librerie della distribuzione Pyodide usate dall'app (le dipendenze si aggiungono da sole)
PACKAGES = ["fastapi", "sqlalchemy", "jinja2", "bcrypt", "pydantic", "httpx", "httpcore", "h11", "certifi", "idna"]
PYODIDE_CORE = ["pyodide.js", "pyodide.asm.mjs", "pyodide.asm.wasm", "python_stdlib.zip"]


def write_base64(source: Path, out: Path) -> None:
    """La pagina può servire solo alcuni tipi di file: .zip e .whl diventano testo base64 (.b64.txt)."""
    (out / f"{source.name}.b64.txt").write_text(base64.b64encode(source.read_bytes()).decode("ascii"), "ascii")


def copy_pyodide(dist: Path, out: Path) -> list[str]:
    """Copia il motore e le sole librerie necessarie, con un file di lock ridotto a quelle."""
    lock = json.loads((dist / "pyodide-lock.json").read_text(encoding="utf-8"))
    packages = lock["packages"]
    wanted: set[str] = set()
    todo = list(PACKAGES)
    while todo:
        name = todo.pop().lower().replace("_", "-")
        if name not in wanted:
            wanted.add(name)
            todo.extend(packages[name]["depends"])
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    for name in PYODIDE_CORE:
        if name.endswith(".zip"):
            write_base64(dist / name, out)
        else:
            shutil.copyfile(dist / name, out / name)
    for name in wanted:
        write_base64(dist / packages[name]["file_name"], out)
    lock["packages"] = {name: packages[name] for name in sorted(wanted)}
    (out / "pyodide-lock.json").write_text(json.dumps(lock), encoding="utf-8")
    return sorted(wanted)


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
    parser.add_argument("--pyodide", required=True, type=Path)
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
    shutil.copyfile(DEMO / "demo.sql", out / "demo-data.txt")
    shutil.copyfile(DEMO / "index.html", out / "index.html")
    shutil.copyfile(DEMO / "shell.js", out / "shell.js")
    static = out / "static"
    for sub in ("css", "js", "img", "vendor"):
        if (static / sub).exists():
            shutil.rmtree(static / sub)
        shutil.copytree(ROOT / "app/static" / sub, static / sub)
    loaded = copy_pyodide(args.pyodide, out / "pyodide")
    (out / "packages.json").write_text(json.dumps(loaded), encoding="utf-8")
    print(f"Demo pronta in {out}: {len(bundle)} file dell'app, librerie {', '.join(loaded)}")


if __name__ == "__main__":
    main()
