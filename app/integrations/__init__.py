"""Client asincroni verso i servizi esterni: SSO e gestionale Opiquad, Nextcloud, Acronis, Proxmox, SMTP."""


class IntegrationError(Exception):
    """Errore leggibile dall'operatore, causato da un servizio esterno o dalla sua configurazione."""
