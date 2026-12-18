"""Strumenti tecnici: Acronis Meter e Proxmox FastCheck."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.concurrency import run_in_threadpool
from sqlalchemy.orm import Session

from app.app_settings import get_setting, parse_lines
from app.audit import app_log
from app.config import get_settings
from app.db import get_db
from app.integrations import IntegrationError
from app.integrations.acronis import AcronisClient
from app.integrations.proxmox import ProxmoxClient
from app.web import render, require

router = APIRouter(prefix="/strumenti")


# --------------------------------------------------------------------------------------
# Acronis
# --------------------------------------------------------------------------------------


@router.get("/acronis")
async def acronis(
    request: Request, clienti: str = "", user=Depends(require("acronis.use")), db: Session = Depends(get_db)
):
    settings = get_settings()
    defaults = get_setting(db, "acronis_default_clients")
    names = parse_lines(clienti) if clienti.strip() else []
    reports, missing, error = [], [], None
    if names and settings.acronis_configured:

        def run() -> None:
            with AcronisClient(settings) as client:
                for name in names[:30]:
                    report = client.report(name)
                    if report:
                        reports.append(report)
                    else:
                        missing.append(name)

        try:
            await run_in_threadpool(run)
        except IntegrationError as exc:
            error = str(exc)
        app_log(
            db,
            "acronis",
            f"Report Acronis per {len(names)} clienti.",
            user=user,
            level="ERROR" if error else "INFO",
            clients=names,
            error=error,
        )
    return render(
        request,
        "tools/acronis.html",
        {
            "configured": settings.acronis_configured,
            "clienti": clienti if clienti.strip() else "\n".join(defaults),
            "searched": bool(names),
            "reports": reports,
            "missing": missing,
            "error": error,
            "has_defaults": bool(defaults),
        },
    )


# --------------------------------------------------------------------------------------
# Proxmox
# --------------------------------------------------------------------------------------


def _clusters(selected: str):
    clusters = [c for c in get_settings().proxmox_clusters if c.configured]
    if selected:
        clusters = [c for c in clusters if c.key == selected]
    return clusters


@router.get("/proxmox")
async def proxmox(
    request: Request,
    modo: str = "nome",
    q: str = "",
    tag: list[str] | None = None,
    cluster: str = "",
    spente: bool = False,
    predefinite: bool = False,
    user=Depends(require("proxmox.use")),
    db: Session = Depends(get_db),
):
    settings = get_settings()
    tags = [t for t in (tag or []) if t]
    names = parse_lines(q) if modo == "nome" else []
    if predefinite:
        names, modo = get_setting(db, "proxmox_default_vms"), "nome"
    searched = bool(names) or (modo == "tag" and bool(tags))
    results: list[dict] = []
    errors: list[str] = []

    if searched:

        def run() -> None:
            for c in _clusters(cluster):
                try:
                    with ProxmoxClient(c, verify_tls=settings.proxmox_verify_tls) as client:
                        if modo == "tag":
                            results.extend(client.search(tags=tags, only_running=not spente))
                        else:
                            for name in names[:50]:
                                results.extend(client.search(name=name, only_running=not spente))
                except IntegrationError as exc:
                    errors.append(str(exc))

        await run_in_threadpool(run)
        unique = {(r["cluster"], r["vmid"]): r for r in results}
        results = sorted(unique.values(), key=lambda r: (r["cluster"], r["name"].lower()))
        app_log(
            db,
            "proxmox",
            f"Ricerca Proxmox ({modo}): {len(results)} VM trovate.",
            user=user,
            level="WARNING" if errors else "INFO",
            names=names,
            tags=tags,
            errors=errors,
        )

    return render(
        request,
        "tools/proxmox.html",
        {
            "clusters": settings.proxmox_clusters,
            "modo": modo,
            "q": q,
            "tags": tags,
            "cluster": cluster,
            "spente": spente,
            "searched": searched,
            "results": results,
            "errors": errors,
            "has_defaults": bool(get_setting(db, "proxmox_default_vms")),
            "predefinite": predefinite,
        },
    )


@router.get("/proxmox/tag")
async def proxmox_tags(cluster: str = "", user=Depends(require("proxmox.use"))):
    settings = get_settings()

    def run() -> list[str]:
        found: set[str] = set()
        for c in _clusters(cluster):
            with ProxmoxClient(c, verify_tls=settings.proxmox_verify_tls) as client:
                found |= client.all_tags()
        return sorted(found, key=str.lower)

    try:
        return {"tags": await run_in_threadpool(run)}
    except IntegrationError as exc:
        raise HTTPException(502, str(exc)) from exc
