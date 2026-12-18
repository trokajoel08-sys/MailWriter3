"""Catalogo permessi e struttura dei menu."""

from __future__ import annotations

from dataclasses import dataclass, field

PERMISSIONS: dict[str, dict[str, str]] = {
    "MailWriter": {
        "mailwriter.use": "Comporre e inviare email ai clienti",
        "mailwriter2.manage_services": "Gestire servizi e template email",
        "mailwriter2.add_service": "Creare nuovi servizi",
        "mailwriter2.manage_recipients": "Gestire lo storico destinatari",
    },
    "Dashboard": {
        "dashboard.view": "Vedere la dashboard",
    },
    "Strumenti": {
        "acronis.use": "Usare Acronis Meter",
        "acronis.manage": "Gestire i clienti di default di Acronis Meter",
        "proxmox.use": "Usare ProxmoxFastCheck",
        "proxmox.manage_defaults": "Gestire le VM di default di ProxmoxFastCheck",
    },
    "Magazzino": {
        "magazzino.manage_categories": "Gestire categorie e attributi",
        "magazzino.manage_products": "Gestire prodotti",
        "magazzino.manage_assignments": "Gestire assegnazioni",
        "magazzino.manage_customers": "Gestire clienti",
        "magazzino.manage_warranties": "Gestire garanzie dei prodotti",
        "magazzino.manage_warranty_types": "Gestire tipi di garanzia",
        "magazzino.view_logs": "Vedere il registro del magazzino",
        "magazzino.export": "Esportare il magazzino in Excel",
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
    "mail": ("Email", "logs.view_mail"),
    "nextcloud": ("Nextcloud", "logs.nextcloud"),
    "acronis": ("Ricerche Acronis", "logs.view_acronis"),
    "proxmox": ("Ricerche Proxmox", "logs.view_proxmox"),
    "sso": ("SSO", "logs.view"),
    "stats": ("Generazioni email", "logs.view_mail"),
}


@dataclass
class MenuItem:
    label: str
    icon: str = ""
    href: str | None = None
    permission: str | None = None
    match: str | None = None  # prefisso path che rende la voce attiva
    children: list[MenuItem] = field(default_factory=list)

    def visible_children(self, user) -> list[MenuItem]:
        return [c for c in self.children if c.permission is None or user.has_permission(c.permission)]

    def is_visible(self, user) -> bool:
        if self.children:
            return bool(self.visible_children(user))
        return self.permission is None or user.has_permission(self.permission)

    def is_active(self, path: str) -> bool:
        if self.children:
            return any(c.is_active(path) for c in self.children)
        target = self.match or self.href or ""
        if path == self.href:
            return True
        return bool(target) and target != "/" and (path == target or path.startswith(target.rstrip("/") + "/"))


MENU: list[MenuItem] = [
    MenuItem("Scrivi email", "ti-mail", "/", "mailwriter.use", match="/compose"),
    MenuItem("Dashboard", "ti-layout-dashboard", "/dashboard", "dashboard.view"),
    MenuItem(
        "Magazzino",
        "ti-building-warehouse",
        children=[
            MenuItem("Prodotti", "ti-package", href="/magazzino/prodotti", permission="magazzino.manage_products"),
            MenuItem(
                "Assegnazioni",
                "ti-arrows-exchange",
                href="/magazzino/assegnazioni",
                permission="magazzino.manage_assignments",
            ),
            MenuItem("Clienti", "ti-building", href="/magazzino/clienti", permission="magazzino.manage_customers"),
            MenuItem(
                "Garanzie",
                "ti-shield-check",
                href="/magazzino/garanzie",
                permission="magazzino.manage_warranties",
            ),
            MenuItem("Categorie", "ti-category", href="/magazzino/categorie", permission="magazzino.manage_categories"),
            MenuItem(
                "Tipi di garanzia",
                "ti-certificate",
                href="/magazzino/tipi-garanzia",
                permission="magazzino.manage_warranty_types",
            ),
            MenuItem("Registro", "ti-history", href="/magazzino/registro", permission="magazzino.view_logs"),
        ],
    ),
    MenuItem(
        "Strumenti",
        "ti-tool",
        children=[
            MenuItem("Acronis Meter", "ti-cloud-data-connection", href="/strumenti/acronis", permission="acronis.use"),
            MenuItem("Proxmox FastCheck", "ti-server", href="/strumenti/proxmox", permission="proxmox.use"),
        ],
    ),
]

# Area di configurazione: sta a destra nell'header, separata dal lavoro quotidiano.
ADMIN_MENU = MenuItem(
    "Configurazione",
    "ti-adjustments-horizontal",
    match="/admin",
    children=[
        MenuItem("Servizi email", "ti-template", "/admin/servizi", "mailwriter2.manage_services"),
        MenuItem("Destinatari", "ti-address-book", "/admin/destinatari", "mailwriter2.manage_recipients"),
        MenuItem("Utenti e permessi", "ti-users", "/admin/utenti", "users.manage"),
        MenuItem("Default strumenti", "ti-settings-cog", "/admin/strumenti", "acronis.manage"),
        MenuItem("Log attività", "ti-history", "/admin/log", "logs.view"),
    ],
)


def first_allowed_url(user) -> str:
    """Prima pagina a cui l'utente ha accesso (destinazione dopo il login)."""
    for item in [*MENU, ADMIN_MENU]:
        if not item.is_visible(user):
            continue
        if item.href:
            return item.href
        children = item.visible_children(user)
        if children and children[0].href:
            return children[0].href
    return "/profilo"
