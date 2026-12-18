"""Strumenti tecnici: Acronis Meter e Proxmox FastCheck."""

from __future__ import annotations

import asyncio

from fastapi import APIRouter, Depends, Request
from fastapi.responses import JSONResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.audit import log_event
from app.core.config import ProxmoxCluster, get_settings
from app.core.db import get_db
from app.core.store import get_setting, parse_lines
from app.core.web import render, require
from app.integrations import IntegrationError
from app.integrations.acronis import AcronisClient
from app.integrations.proxmox import ProxmoxClient
from app.models import User

router = APIRouter(prefix="/strumenti")


@router.get("/acronis")
async def acronis(
    request: Request,
    clienti: str = "",
    user: User = Depends(require("acronis.use")),
    db: AsyncSession = Depends(get_db),
):
    settings = get_settings()
    defaults = await get_setting(db, "acronis_default_clients")
    names = parse_lines(clienti)[:30]
    reports: list[dict] = []
    missing: list[str] = []
    error = None
    if names and settings.acronis_configured:
        try:
            async with AcronisClient(settings) as client:
                found = await asyncio.gather(*(client.report(name) for name in names))
            for name, report in zip(names, found, strict=True):
                if report:
                    reports.append(report)
                else:
                    missing.append(name)
        except IntegrationError as exc:
            error = str(exc)
        await log_event(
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
        },
    )


def _clusters(selected: str) -> list[ProxmoxCluster]:
    clusters = [c for c in get_settings().proxmox_clusters if c.configured]
    return [c for c in clusters if c.key == selected] if selected else clusters


async def _search_cluster(cluster: ProxmoxCluster, **kwargs) -> list[dict]:
    async with ProxmoxClient(cluster, verify_tls=get_settings().proxmox_verify_tls) as client:
        return await client.search(**kwargs)


@router.get("/proxmox")
async def proxmox(
    request: Request,
    modo: str = "nome",
    q: str = "",
    tag: list[str] | None = None,
    cluster: str = "",
    spente: bool = False,
    predefinite: bool = False,
    user: User = Depends(require("proxmox.use")),
    db: AsyncSession = Depends(get_db),
):
    tags = [t for t in (tag or []) if t]
    names = parse_lines(q)[:50] if modo == "nome" else []
    if predefinite:
        names, modo = await get_setting(db, "proxmox_default_vms"), "nome"
    searched = bool(names) or (modo == "tag" and bool(tags))
    results: list[dict] = []
    errors: list[str] = []
    if searched:
        kwargs = {"tags": tags} if modo == "tag" else {"names": names}
        outcomes = await asyncio.gather(
            *(_search_cluster(c, only_running=not spente, **kwargs) for c in _clusters(cluster)),
            return_exceptions=True,
        )
        for outcome in outcomes:
            if isinstance(outcome, IntegrationError):
                errors.append(str(outcome))
            elif isinstance(outcome, BaseException):
                raise outcome
            else:
                results.extend(outcome)
        results.sort(key=lambda r: (r["cluster"], r["name"].lower()))
        await log_event(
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
            "clusters": get_settings().proxmox_clusters,
            "modo": modo,
            "q": q,
            "tags": tags,
            "cluster": cluster,
            "spente": spente,
            "searched": searched,
            "results": results,
            "errors": errors,
            "has_defaults": bool(await get_setting(db, "proxmox_default_vms")),
            "predefinite": predefinite,
        },
    )


@router.get("/proxmox/tag")
async def proxmox_tags(cluster: str = "", user: User = Depends(require("proxmox.use"))):
    async def tags_of(c: ProxmoxCluster) -> set[str]:
        async with ProxmoxClient(c, verify_tls=get_settings().proxmox_verify_tls) as client:
            return await client.all_tags()

    try:
        found = await asyncio.gather(*(tags_of(c) for c in _clusters(cluster)))
    except IntegrationError as exc:
        return JSONResponse({"ok": False, "message": str(exc)}, status_code=502)
    return {"tags": sorted(set().union(*found), key=str.lower)}
