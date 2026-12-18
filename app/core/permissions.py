"""Catalogo dei permessi e struttura dei menu."""

from __future__ import annotations

from dataclasses import dataclass, field

PERMISSIONS: dict[str, dict[str, str]] = {
    "Email": {
        "mailwriter.use": "Scrivere e inviare email ai clienti",
        "mailwriter2.manage_services": "Gestire servizi e template email",
        "mailwriter2.add_service": "Creare nuovi servizi",
        "mailwriter2.manage_recipients": "Gestire lo storico destinatari",
    },
    "Dashboard": {
        "dashboard.view": "Vedere la dashboard",
    },
    "Strumenti": {
        "acronis.use": "Usare Acronis Meter",
        "acronis.manage": "Gestire i clienti predefiniti di Acronis Meter",
        "proxmox.use": "Usare Proxmox FastCheck",
        "proxmox.manage_defaults": "Gestire le VM predefinite di Proxmox FastCheck",
    },
    "Amministrazione": {
        "users.manage": "Gestire utenti e permessi",
        "logs.view": "Vedere il log attività",
        "logs.view_mail": "Vedere il log email",
        "logs.nextcloud": "Vedere il log Nextcloud",
        "logs.view_acronis": "Vedere il log ricerche Acronis",
        "logs.view_proxmox": "Vedere il log ricerche Proxmox",
    },
}

ALL_PERMISSIONS: set[str] = {key for group in PERMISSIONS.values() for key in group}

LOG_CHANNELS: dict[str, tuple[str, str]] = {
    "activity": ("Attività", "logs.view"),
    "mail": ("Email inviate", "logs.view_mail"),
    "stats": ("Anteprime", "logs.view_mail"),
    "nextcloud": ("Nextcloud", "logs.nextcloud"),
    "acronis": ("Acronis", "logs.view_acronis"),
    "proxmox": ("Proxmox", "logs.view_proxmox"),
    "sso": ("SSO", "logs.view"),
}


@dataclass
class MenuItem:
    label: str
    icon: str
    href: str = ""
    permission: str | None = None
    match: str = ""
    any_of: tuple[str, ...] = ()
    children: list[MenuItem] = field(default_factory=list)

    def allowed(self, user) -> bool:
        if self.children:
            return any(c.allowed(user) for c in self.children)
        if self.any_of:
            return any(user.has_permission(p) for p in self.any_of)
        return self.permission is None or user.has_permission(self.permission)

    def visible_children(self, user) -> list[MenuItem]:
        return [c for c in self.children if c.allowed(user)]

    def is_active(self, path: str) -> bool:
        if self.children:
            return any(c.is_active(path) for c in self.children)
        target = self.match or self.href
        if path == self.href:
            return True
        return target not in ("", "/") and (path == target or path.startswith(target.rstrip("/") + "/"))


MENU: list[MenuItem] = [
    MenuItem("Scrivi email", "ti-mail", "/", "mailwriter.use"),
    MenuItem("Dashboard", "ti-layout-dashboard", "/dashboard", "dashboard.view"),
    MenuItem(
        "Strumenti",
        "ti-tool",
        children=[
            MenuItem("Acronis Meter", "ti-cloud-data-connection", "/strumenti/acronis", "acronis.use"),
            MenuItem("Proxmox FastCheck", "ti-server", "/strumenti/proxmox", "proxmox.use"),
        ],
    ),
]

ADMIN_MENU = MenuItem(
    "Configurazione",
    "ti-adjustments-horizontal",
    children=[
        MenuItem("Servizi email", "ti-template", "/admin/servizi", "mailwriter2.manage_services"),
        MenuItem("Destinatari", "ti-address-book", "/admin/destinatari", "mailwriter2.manage_recipients"),
        MenuItem("Utenti e permessi", "ti-users", "/admin/utenti", "users.manage"),
        MenuItem(
            "Default strumenti",
            "ti-settings-cog",
            "/admin/strumenti",
            any_of=("acronis.manage", "proxmox.manage_defaults"),
        ),
        MenuItem(
            "Log attività",
            "ti-history",
            "/admin/log",
            any_of=tuple(perm for _, perm in LOG_CHANNELS.values()),
        ),
    ],
)


def first_allowed_url(user) -> str:
    """Prima pagina a cui l'utente ha accesso (destinazione dopo il login)."""
    for item in [*MENU, ADMIN_MENU]:
        if not item.allowed(user):
            continue
        if item.href:
            return item.href
        return item.visible_children(user)[0].href
    return "/profilo"
