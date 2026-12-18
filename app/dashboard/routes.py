"""Dashboard: andamento delle email generate e inviate."""

from __future__ import annotations

from collections import Counter
from datetime import date, datetime, timedelta

from fastapi import APIRouter, Depends, Request
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_db
from app.core.web import render, require
from app.mail.schema import ACTIONS
from app.models import AppLog, Recipient, User

router = APIRouter()
GIORNI = ["lun", "mar", "mer", "gio", "ven", "sab", "dom"]


async def mail_stats(db: AsyncSession, today: date | None = None) -> dict:
    today = today or date.today()
    since = datetime.combine(today - timedelta(days=29), datetime.min.time())
    previous = since - timedelta(days=30)
    rows = (
        await db.execute(
            select(AppLog.channel, AppLog.level, AppLog.timestamp, AppLog.context).where(
                AppLog.channel.in_(("stats", "mail")), AppLog.timestamp >= previous
            )
        )
    ).all()
    sent_day: Counter[date] = Counter()
    by_service: Counter[str] = Counter()
    by_action: Counter[str] = Counter()
    by_user: Counter[str] = Counter()
    sent = failed = previews = sent_before = 0
    for channel, level, stamp, context in rows:
        ctx = context or {}
        recent = stamp >= since
        if channel == "mail":
            ok = level != "ERROR"
            if not recent:
                sent_before += ok
                continue
            if ok:
                sent += 1
                sent_day[stamp.date()] += 1
                for name in ctx.get("services") or []:
                    by_service[name] += 1
                by_user[ctx.get("username") or "—"] += 1
            else:
                failed += 1
        elif recent:
            previews += 1
            by_action[ctx.get("action") or "attivazione"] += 1
    days = [today - timedelta(days=i) for i in range(29, -1, -1)]
    daily = [{"day": d.isoformat(), "label": f"{GIORNI[d.weekday()]} {d.day}", "count": sent_day[d]} for d in days]
    top_recipients = (
        await db.execute(select(Recipient.email, Recipient.send_count).order_by(Recipient.send_count.desc()).limit(6))
    ).all()
    return {
        "sent": sent,
        "sent_before": sent_before,
        "failed": failed,
        "previews": previews,
        "recipients": await db.scalar(select(func.count()).select_from(Recipient)) or 0,
        "daily": daily,
        "max_daily": max((d["count"] for d in daily), default=0),
        "top_services": by_service.most_common(8),
        "by_action": [(label, by_action.get(key, 0)) for key, label in ACTIONS.items()],
        "top_users": by_user.most_common(5),
        "top_recipients": [(email, count) for email, count in top_recipients],
    }


@router.get("/dashboard")
async def dashboard(
    request: Request, user: User = Depends(require("dashboard.view")), db: AsyncSession = Depends(get_db)
):
    return render(request, "dashboard.html", {"stats": await mail_stats(db)})
