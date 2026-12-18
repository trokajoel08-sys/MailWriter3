"""Logica di business, indipendente da HTTP e template."""


class DomainError(Exception):
    """Errore di regola di business, con messaggio per l'operatore e codice HTTP suggerito."""

    def __init__(self, message: str, status_code: int = 400):
        super().__init__(message)
        self.message = message
        self.status_code = status_code
