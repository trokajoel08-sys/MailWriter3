"""Servizi predefiniti, convertiti dai vecchi builder PHP di MailWriter2.

Al primo avvio (o dopo la migrazione da MailWriter2) `sync_builtin_services` inserisce
quelli mancanti e completa campi/template dei servizi esistenti senza toccare nome e stato.
Tutto resta poi modificabile da Impostazioni → Servizi email.

Nei template i nomi campo con il trattino si scrivono con il trattino basso:
il campo "basic-smart" diventa {{ basic_smart }}.
"""

from __future__ import annotations

from typing import Any

from sqlalchemy.orm import Session

from app.models import MailService

GREETING_ONLY = "Gentile Cliente,<br>Ti ringraziamo per averci scelto."
DETAILS = "<p>Di seguito trovi i dettagli relativi all’attivazione del servizio.</p>"

ASSISTENZA_OPTIONS = [
    {"value": "LUN-VEN 8.30-19; SAB 9-12.30", "label": "Standard"},
    {"value": "24X7 (NUMERO REPERIBILITA' 349.4275.617)", "label": "24x7"},
]
BANDA_UNITS = [{"value": "Mb/s", "label": "Mb/s"}, {"value": "Gb/s", "label": "Gb/s"}]
ALLEGATI = {
    "name": "allegati",
    "label": "Allegati",
    "type": "file",
    "col": 12,
    "help": "I file vengono caricati su Nextcloud e il cliente riceve un link valido un anno.",
}


def f(name: str, label: str, type: str = "text", **extra: Any) -> dict[str, Any]:  # noqa: A002
    return {"name": name, "label": label, "type": type, **extra}


def opts(*pairs: tuple[str, str]) -> list[dict[str, str]]:
    return [{"value": v, "label": label} for v, label in pairs]


BUILTIN_SERVICES: list[dict[str, Any]] = [
    # ------------------------------------------------------------------ standard
    {
        "id": "s-1",
        "name": "Zimbra Mail 3D",
        "heading": "POSTA ELETTRONICA ZIMBRA MAIL 3D",
        "fields": [
            f("dominio", "Dominio", required=True, placeholder="example.com", col=5),
            f("basic-smart", "Caselle Basic Smart", "number", default="0", min=0, col=3),
            f("smart", "Caselle Smart", "number", default="0", min=0, col=3),
            f("basic-plus", "Caselle Basic Plus", "number", default="0", min=0, col=3),
            f("plus", "Caselle Plus", "number", default="0", min=0, col=3),
            f("gb", "Quota GB", "number", required=True, default="10", min=10, col=3),
            f("email", "Email amministratore", "email", required=True, col=5),
            f("password", "Password amministratore", required=True, col=4),
            f(
                "utenti",
                "Caselle utente create",
                "textarea",
                col=12,
                placeholder="Una casella per riga, con le relative credenziali…",
            ),
        ],
        "body": """<p>Piattaforma di posta elettronica collaborativa che integra email, calendario e contatti in un’unica interfaccia sicura e personalizzabile.</p>
"""
        + DETAILS
        + """
<p><strong>Dominio:</strong> {{ dominio }}</p>
{% if basic_smart and basic_smart != '0' %}<p><strong>Numero caselle BASIC SMART:</strong> {{ basic_smart }}</p>{% endif %}
{% if smart and smart != '0' %}<p><strong>Numero caselle SMART:</strong> {{ smart }}</p>{% endif %}
{% if basic_plus and basic_plus != '0' %}<p><strong>Numero caselle BASIC PLUS:</strong> {{ basic_plus }}</p>{% endif %}
{% if plus and plus != '0' %}<p><strong>Numero caselle PLUS:</strong> {{ plus }}</p>{% endif %}
<p><strong>Numero GB di spazio:</strong> {{ gb }}</p>
<p><strong>Casella amministratore:</strong> {{ email }}</p>
<p><strong>Password:</strong> {{ password }}</p>
{% if utenti %}<p><strong>Sono state create le seguenti caselle di posta:</strong><br>{{ utenti | nl2br }}</p>{% endif %}""",
    },
    {
        "id": "s-2",
        "name": "Microsoft 365",
        "heading": "MICROSOFT 365",
        "fields": [
            f("dominio", "Dominio", required=True, placeholder="example.com", col=5),
            f(
                "licenze",
                "Licenze e quantità",
                "textarea",
                required=True,
                col=6,
                placeholder="Una licenza per riga, con la quantità…",
            ),
            f(
                "utenti",
                "Utenti Microsoft creati",
                "textarea",
                col=6,
                placeholder="Un utente per riga, con le relative credenziali…",
            ),
        ],
        "body": """<p>Soluzione Microsoft per produttività e collaborazione aziendale: email, documenti e applicazioni accessibili da qualsiasi dispositivo.</p>
"""
        + DETAILS
        + """
<p><strong>Dominio:</strong> {{ dominio }}</p>
<p><strong>Tipologia di licenze:</strong><br>{{ licenze | nl2br }}</p>
{% if utenti %}<p><strong>Sono state create le seguenti caselle di posta:</strong><br>{{ utenti | nl2br }}</p>{% endif %}
<p><strong>Vuoi aumentare la sicurezza del tuo account Microsoft 365?</strong><br>
L'autenticazione a più fattori (MFA) aggiunge un ulteriore livello di protezione al tuo account. Segui la guida per configurarla in pochi minuti: https://www.opiquad.it/microsoft-365-mfa/</p>""",
    },
    {
        "id": "s-3",
        "name": "Email Security",
        "heading": "EMAIL SECURITY",
        "fields": [
            f("dominio", "Dominio", required=True, placeholder="example.com", col=5),
            f(
                "server",
                "Server Email Security",
                "select",
                required=True,
                col=5,
                default="https://esva01cl03.promo.it",
                options=opts(
                    ("https://esva01cl01.promo.it", "esva01cl01.promo.it"),
                    ("https://esva01cl02.promo.it", "esva01cl02.promo.it"),
                    ("https://esva01cl03.promo.it", "esva01cl03.promo.it"),
                ),
            ),
        ],
        "body": """<p>Protezione avanzata contro spam, phishing e malware per garantire la sicurezza della tua posta elettronica.</p>
"""
        + DETAILS
        + """
<p>Il nuovo filtro EMAIL SECURITY sarà attivo completamente entro massimo 24 ore dalla ricezione di questa email.</p>
<p><strong>Dominio:</strong> {{ dominio }}</p>
<p>-- portale di accesso utente --<br>
permette di gestire i propri filtri personalizzandoli per account ed inoltre di recuperare le email filtrate (quelle di spam fino un massimo di 28 giorni, quelle consegnate nella propria casella per un massimo di 5 giorni).</p>
<p><strong>Link di accesso:</strong> {{ server }}</p>
<p>Per accedere al pannello potete usare le password delle caselle email sopra riportate.<br>
Ti consigliamo di cambiare le password delle caselle di posta del servizio EMAIL SECURITY ogni sei mesi.</p>""",
    },
    {
        "id": "s-4",
        "name": "OpiSMTP",
        "heading": "OPISMTP",
        "fields": [
            f("username", "Username SMTP", required=True, col=4),
            f("password", "Password SMTP", required=True, col=4),
        ],
        "body": """<p>Servizio SMTP per l’invio sicuro e affidabile di email aziendali, compatibile con ogni client di posta.</p>
"""
        + DETAILS
        + """
<p><strong>Login:</strong> {{ username }}</p>
<p><strong>Password:</strong> {{ password }}</p>
<p><strong>Nome server:</strong> smtp.mail3d.it</p>
<p><strong>porta TCP:</strong> 587 (NO SSL)/465 (SSL)</p>
<p>Garantisce l'invio da qualsiasi connessione: in viaggio, da casa, in ufficio.</p>""",
    },
    {
        "id": "s-5",
        "name": "Hosting",
        "heading": "HOSTING",
        "fields": [
            f(
                "hosting",
                "Tipo di WebHosting",
                "select",
                required=True,
                col=4,
                options=opts(
                    ("WebHosting L", "WebHosting L"),
                    ("WebHosting XL", "WebHosting XL"),
                    ("WebHosting XXL", "WebHosting XXL"),
                ),
            ),
            f("dominio", "Dominio", required=True, placeholder="example.com", col=5),
            f("username", "Username FTP/Plesk/DB/nome DB", required=True, col=4),
            f("password", "Password FTP/Plesk/DB", required=True, col=4),
            f(
                "server",
                "Server Plesk",
                "select",
                required=True,
                col=4,
                default="php8p04.opiquad.it",
                options=opts(
                    ("php7p02.promo.it", "php7p02"),
                    ("php7p03.promo.it", "php7p03"),
                    ("php7p04.promo.it", "php7p04"),
                    ("php7p05.opiquad.it", "php7p05"),
                    ("php8p01.opiquad.it", "php8p01"),
                    ("php8p03.opiquad.it", "php8p03"),
                    ("php8p04.opiquad.it", "php8p04"),
                ),
            ),
        ],
        "body": """{% set ips = {
  'php7p02.promo.it': ('212.78.2.71', '172.25.0.14'),
  'php7p03.promo.it': ('212.78.2.72', '172.25.0.15'),
  'php7p04.promo.it': ('212.78.2.74', '172.25.0.19'),
  'php7p05.opiquad.it': ('212.78.14.104', '172.25.0.27'),
  'php8p01.opiquad.it': ('212.78.2.75', '172.25.0.23'),
  'php8p03.opiquad.it': ('212.78.14.102', '172.25.0.25'),
  'php8p04.opiquad.it': ('212.78.14.103', '172.25.0.26'),
}.get(server, ('', '')) %}
<p>Spazio web performante e affidabile per ospitare il tuo sito o la tua applicazione online.</p>
"""
        + DETAILS
        + """
<p><strong>Nome servizio:</strong> {{ hosting }}</p>
<p><strong>Dominio:</strong> {{ dominio }}</p>
<p><strong>Login:</strong> {{ username }}</p>
<p><strong>Password:</strong> {{ password }}</p>
<p><strong>Server FTP:</strong> {{ server }}</p>
<p><strong>Indirizzo ip per record www:</strong> {{ ips[0] }}</p>
<p><strong>Directory per pubblicare file web:</strong> /httpdocs/</p>
<p><strong>Pannello plesk per attivare phpMyAdmin:</strong> https://{{ server }}:8443/ (usare stesse credenziali ftp o sql)</p>
<p><strong>Nome Database:</strong> {{ username }}</p>
<p><strong>Login Database:</strong> {{ username }}</p>
<p><strong>Password Database:</strong> {{ password }}</p>
<p><strong>Server Database:</strong> {{ ips[1] }}</p>
<p><strong>Pannello Plesk:</strong> https://{{ server }}:8443/</p>
<p><strong>Url statistiche:</strong> https://{{ dominio }}/plesk-stat/webstat/<br>(utente e password come hosting)</p>
<p>Puoi approfondire le caratteristiche del servizio di hosting qui: https://www.opiquad.it/hosting/</p>""",
    },
    {
        "id": "s-6",
        "name": "Hosting Backup",
        "heading": "HOSTING BACKUP",
        "fields": [f("dominio", "Dominio", required=True, placeholder="example.com", col=5)],
        "body": """<p>Servizio di backup automatico dei dati del tuo hosting per garantire sicurezza e ripristino immediato in caso di necessità.</p>
"""
        + DETAILS
        + """
<p><strong>Dominio hosting: </strong>{{ dominio }}</p>
<p>Il servizio HOSTING BACKUP consente di avere a disposizione, in un'area separata dal proprio sito, il contenuto presente nell'hosting ed il relativo database.<br>Le copie di backup vengono generate automaticamente ed inserite nell'apposita area riservata.<br>
Il recupero del backup potrà essere richiesto in qualsiasi momento alla divisione tecnica, scrivendo un'email a <a href="mailto:support-csi@opiquad.it">support-csi@opiquad.it</a>.</p>
<p>Il servizio Hosting Backup è conforme al GDPR e garantisce la protezione dei dati personali attraverso backup giornalieri che prevengono ogni rischio di perdita accidentale (Approfondimenti: GDPR - art. 5, comma 1, par. f).</p>""",
    },
    {
        "id": "s-7",
        "name": "Redirect Web",
        "heading": "REDIRECT WEB",
        "fields": [
            f("dominio-sorgente", "URL sorgente", required=True, placeholder="https://example.com", col=5),
            f("dominio-destinazione", "URL destinazione", required=True, placeholder="https://destination.com", col=5),
        ],
        "body": """<p>Servizio di redirect per indirizzare automaticamente i visitatori verso il dominio desiderato.</p>
"""
        + DETAILS
        + """
<p><strong>Url sorgente:</strong> {{ dominio_sorgente }}</p>
<p><strong>Url destinazione:</strong> {{ dominio_destinazione }}</p>""",
    },
    {
        "id": "s-8",
        "name": "OpiBox",
        "heading": "OPIBOX",
        "fields": [
            f("dominio", "Indirizzo OpiBox", required=True, placeholder="https://opibox.opiquad.it", col=6),
            f("username", "Username amministratore cliente", required=True, col=4),
            f("password", "Password", required=True, col=4),
        ],
        "body": """<p>Spazio cloud sicuro per archiviare, condividere e sincronizzare file aziendali, sempre accessibile da qualsiasi dispositivo.</p>
"""
        + DETAILS
        + """
<p><strong>Indirizzo OpiBox:</strong> {{ dominio }}</p>
<p><strong>Username amministratore:</strong> {{ username }}</p>
<p><strong>Password:</strong> {{ password }}</p>""",
    },
    {
        "id": "s-9",
        "name": "Housing",
        "heading": "HOUSING",
        "fields": [
            f("u-rack", "Unità rack", "number", required=True, default="0", min=0, col=2),
            f("potenza", "Potenza assorbita (W)", "number", required=True, default="0", min=0, col=3),
            f("banda", "Banda", "number", required=True, default="0", min=0, col=2),
            f("banda-unit", "Unità banda", "select", default="Mb/s", options=BANDA_UNITS, col=2),
            f("ip", "IP assegnati", required=True, placeholder="212.78.X.X, 212.78.Y.Y", col=5),
            f(
                "assistenza",
                "Assistenza",
                "select",
                options=ASSISTENZA_OPTIONS,
                default=ASSISTENZA_OPTIONS[0]["value"],
                col=5,
            ),
        ],
        "body": """<p>Soluzione dedicata per la gestione e la sicurezza dei tuoi server fisici, ospitati in infrastruttura ad alte prestazioni.</p>
"""
        + DETAILS
        + """
<p><strong>N. unità rack:</strong> {{ u_rack }}</p>
<p><strong>Potenza assorbita:</strong> {{ potenza }}W</p>
<p><strong>Banda assegnata:</strong> {{ banda }} {{ banda_unit }}</p>
<p><strong>IP assegnati:</strong> {{ ip }}</p>
<p><strong>Assistenza promocare:</strong> {{ assistenza }}</p>
<p>Maggiori informazioni sul nostro Data Center? Visita il nuovo sito a questo link <a href="https://www.opiquad.it/op-connect/proteggere/data-center/">https://www.opiquad.it/op-connect/proteggere/data-center/</a></p>""",
    },
    {
        "id": "s-10",
        "name": "Virtual Housing",
        "heading": "VIRTUAL HOUSING",
        "fields": [
            f("cpu", "CPU (core)", "number", required=True, default="0", min=0, col=2),
            f("ram", "RAM (GB)", "number", required=True, default="0", min=0, col=2),
            f("disco", "Spazio disco", "number", required=True, default="0", min=0, col=2),
            f("disco-unit", "Unità disco", "select", default="GB", options=opts(("GB", "GB"), ("TB", "TB")), col=2),
            f("banda", "Banda", "number", required=True, default="0", min=0, col=2),
            f("banda-unit", "Unità banda", "select", default="Mb/s", options=BANDA_UNITS, col=2),
            f("ip", "IP assegnati", required=True, placeholder="212.78.X.X, 212.78.Y.Y", col=5),
            f("username", "Username Sangfor", required=True, col=4),
            f("password", "Password Sangfor", required=True, col=4),
            f(
                "assistenza",
                "Assistenza",
                "select",
                options=ASSISTENZA_OPTIONS,
                default=ASSISTENZA_OPTIONS[0]["value"],
                col=5,
            ),
        ],
        "body": """<p>Soluzione virtuale per ospitare i tuoi sistemi in un ambiente cloud dedicato, scalabile e costantemente monitorato.</p>
"""
        + DETAILS
        + """
<p><strong>CPU:</strong> {{ cpu }}</p>
<p><strong>RAM:</strong> {{ ram }} GB</p>
<p><strong>Storage:</strong> {{ disco }} {{ disco_unit }}</p>
<p><strong>Banda:</strong> {{ banda }} {{ banda_unit }}</p>
<p><strong>IP assegnati:</strong> {{ ip }}</p>
<p><strong>Assistenza promocare:</strong> {{ assistenza }}</p>
<p><strong>Portale IaaS:</strong> https://cloud.opiquad.it:9443</p>
<p><strong>Username:</strong> {{ username }}</p>
<p><strong>Password:</strong> {{ password }}</p>
<p>Per l'attivazione della licenza Windows contattaci tramite i canali di supporto elencati in fondo a questa email, una volta che la VM sarà online.<br>Ci collegheremo e installeremo la KEY di attivazione Windows.</p>
<p>Per configurare e gestire la tua VM, consulta la guida operativa: <a href="https://www.opiquad.it/wp-content/uploads/2026/03/D-SEC-82.-Guida-operativa-Green-Cloud-eng.pdf">https://www.opiquad.it/wp-content/uploads/2026/03/D-SEC-82.-Guida-operativa-Green-Cloud-eng.pdf</a></p>
<p>Maggiori informazioni sul nostro Data Center? Visita il nuovo sito a questo link <a href="https://www.opiquad.it/op-connect/proteggere/data-center/">https://www.opiquad.it/op-connect/proteggere/data-center/</a></p>""",
    },
    {
        "id": "s-11",
        "name": "Posta Elettronica Certificata",
        "heading": "POSTA ELETTRONICA CERTIFICATA",
        "fields": [
            f("pec", "Email certificata", "email", required=True, placeholder="pec@promopec.it", col=5),
            f("userid", "User ID", required=True, col=3),
            f("email-contatto", "Email di contatto cliente", "email", required=True, col=5),
            f("codice-attivazione", "Codice di attivazione", required=True, col=3),
            f("nome", "Nome", required=True, col=4),
            f("cognome", "Cognome", required=True, col=4),
            f("codice-fiscale", "Codice fiscale", required=True, col=5),
            f("partita-iva", "Legale rappresentante dell'impresa", col=5),
        ],
        "body": """<p>Servizio di Posta Elettronica Certificata (PEC) per comunicazioni ufficiali con valore legale e tracciabilità garantita.</p>
"""
        + DETAILS
        + """
<p><strong>Email Certificata: {{ pec }}</strong></p>
<p><strong>Userid: {{ userid }}</strong></p>
<p>Email contatto cliente: {{ email_contatto }}</p>
<p>Codice attivazione: {{ codice_attivazione }}</p>
<p>Nome: {{ nome }}</p>
<p>Cognome: {{ cognome }}</p>
<p>Codice fiscale: {{ codice_fiscale }}</p>
{% if partita_iva %}<p>Legale rappresentante dell'impresa: {{ partita_iva }}</p>{% endif %}
<p><b>Webmail e configurazione funzionalità aggiuntive:</b> <a href="http://webmail.promopec.it">http://webmail.promopec.it</a> o <a href="https://legalmail.infocert.it">https://legalmail.infocert.it</a></p>
<p>Per rendere operativa la Posta Elettronica Certificata, è necessario <b>seguire le istruzioni che verranno inviate via email da InfoCert</b> (mittente: no-reply@infocert.it).<br>
L’email viene inviata automaticamente e può arrivare entro 24–48 ore dall’attivazione del servizio.</p>
<p>È inoltre possibile attivare la funzionalità di archivio di sicurezza, che consente di salvare la posta online, accedendo alla sezione “Opzioni” → “Archivio di Sicurezza” nella webmail.</p>
<p><b>Dati per la configurazione del client di posta:</b><br>
La Posta Elettronica Certificata può essere configurata su Microsoft Outlook 5.50 o su altri client di posta con caratteristiche equivalenti o superiori.<br>
Per la configurazione, puoi consultare la guida dedicata: <a href="https://www.opiquad.it/area-clienti/promo-pec/">https://www.opiquad.it/area-clienti/promo-pec/</a></p>
<p>• <b>tipo di server</b>: POP3 / IMAP<br>
• <b>server di posta in arrivo</b>: mbox.cert.legalmail.it<br>
• <b>server di posta in uscita</b>: sendm.cert.legalmail.it<br>
• <b>autenticazione</b>: per l’invio della posta è richiesta l’autenticazione al server di posta in uscita, abilitando l’apposito parametro<br>
• <b>connessione in ingresso</b>: il server di posta in arrivo utilizza una connessione protetta tramite POP3S (porta 995) oppure IMAPS (porta 993)<br>
• <b>connessione in uscita</b>: per l’invio dei messaggi è necessario utilizzare una connessione sicura SSL/TLS, tramite SMTP STARTTLS (porta 25) oppure SMTPS (porta 465), in base al client di posta utilizzato</p>
<p>Per ulteriori informazioni sul servizio PEC e sulle funzionalità disponibili, puoi consultare la documentazione ufficiale del fornitore InfoCert al seguente link: <b><a href="https://www.infocert.it/documentazione">https://www.infocert.it/documentazione</a></b></p>""",
    },
    {
        "id": "s-12",
        "name": "Assistenza Promocare",
        "heading": "ASSISTENZA PROMOCARE",
        "fields": [
            f(
                "assistenza",
                "Tipo di assistenza",
                "select",
                required=True,
                default="STANDARD",
                col=4,
                options=opts(("STANDARD", "Standard"), ("24x7", "24x7")),
            ),
        ],
        "body": """<p>Servizio di assistenza tecnica dedicato per la gestione e il supporto continuo dei tuoi servizi.</p>
"""
        + DETAILS
        + """
{% if assistenza == '24x7' %}<p><strong>Tipo di assistenza:</strong> 24x7</p>
<p>Il servizio Promocare offre assistenza 24 ore su 24, 7 giorni su 7.<br>Numero di reperibilità: 349 427 5617</p>
{% else %}<p><strong>Tipo di assistenza:</strong> Standard</p>
<p>Servizio di assistenza disponibile Lunedì–Venerdì 8:30–19:00 | Sabato 9:00–12:30</p>{% endif %}""",
    },
    {
        "id": "s-13",
        "name": "Certificato SSL",
        "heading": "CERTIFICATO SSL",
        "fields": [f("dominio", "Nome comune del certificato", required=True, placeholder="www.example.com", col=6)],
        "body": """<p>Certificato di sicurezza SSL per la protezione dei dati e la navigazione sicura sul tuo sito.</p>
"""
        + DETAILS
        + """
<p><strong>Risorsa:</strong> https://{{ dominio }}/</p>""",
    },
    {
        "id": "s-14",
        "name": "Dominio",
        "heading": "DOMINIO",
        "fields": [f("dominio", "Dominio", required=True, placeholder="example.com", col=5)],
        "body": """<p>Attivazione del dominio <strong>{{ dominio }}</strong> e dei servizi DNS ad esso connessi.</p>
<p>Richiedi l'accesso all'area dedicata https://my.opiquad.it per poter gestire in autonomia i DNS del tuo dominio.</p>""",
    },
    {
        "id": "s-15",
        "name": "Dark Web Monitoring",
        "heading": None,
        "fields": [f("licenze", "Numero licenze", "number", required=True, min=1, col=3)],
        "body": """<p>Sistema di monitoraggio proattivo per la protezione dei dati e delle informazioni sensibili online.</p>
"""
        + DETAILS
        + """
<p><strong>Numero di licenze:</strong> {{ licenze }}</p>""",
    },
    {
        "id": "s-16",
        "name": "Mail Archiving",
        "heading": None,
        "fields": [
            f("dominio", "Dominio", required=True, col=5),
            f("amministratore", "Email amministratore", "email", required=True, col=5),
            f("licenze", "Numero licenze", "number", required=True, min=1, col=3),
        ],
        "body": """<p>Archivio sicuro e accessibile per tutte le email aziendali, conforme al GDPR e sempre disponibile per il recupero.</p>
"""
        + DETAILS
        + """
<p><strong>Dominio:</strong> {{ dominio }}</p>
<p><strong>Email amministratore:</strong> {{ amministratore }}</p>
<p><strong>Numero di licenze:</strong> {{ licenze }}</p>""",
    },
    {
        "id": "s-17",
        "name": "RMM",
        "heading": None,
        "fields": [f("licenze", "Numero licenze", "number", required=True, min=1, col=3)],
        "body": """<p>Soluzione per il controllo remoto e la manutenzione proattiva dei dispositivi aziendali, con interventi automatizzati e reportistica avanzata.</p>
"""
        + DETAILS
        + """
<p><strong>Numero di licenze:</strong> {{ licenze }}</p>""",
    },
    {
        "id": "s-18",
        "name": "EDR",
        "heading": None,
        "fields": [f("licenze", "Numero licenze", "number", required=True, min=1, col=3)],
        "body": """<p>Piattaforma di sicurezza avanzata che integra analisi comportamentale e risposta automatica alle minacce informatiche in tempo reale.</p>
"""
        + DETAILS
        + """
<p><strong>Numero di licenze:</strong> {{ licenze }}</p>""",
    },
    # ------------------------------------------------------------------ esclusivi
    {
        "id": "e-1",
        "kind": "exclusive",
        "name": "Comunicazione libera",
        "heading": None,
        "intro": GREETING_ONLY,
        "intro_footer": "Nel caso avessi bisogno di ricontattarci, di seguito trovi i nostri canali di supporto:<br>",
        "remove_commerciale_cc": True,
        "subject": "{{ oggetto }}",
        "fields": [
            f("oggetto", "Oggetto dell'email", required=True, col=6),
            f(
                "corpo",
                "Testo dell'email",
                "textarea",
                required=True,
                col=12,
                placeholder="Come da telefonata intercorsa…",
            ),
            ALLEGATI,
        ],
        "body": "<p>{{ corpo | nl2br }}<br></p>",
    },
    {
        "id": "e-2",
        "kind": "exclusive",
        "name": "Trasferimento dominio",
        "heading": None,
        "intro": GREETING_ONLY,
        "subject": "{% if select == 'avvio' %}Conferma avvio trasferimento - {{ dominio }}"
        "{% else %}Conferma conclusione trasferimento - {{ dominio }}{% endif %}",
        "fields": [
            f(
                "select",
                "Fase del trasferimento",
                "select",
                required=True,
                col=5,
                options=opts(("avvio", "Avvio trasferimento"), ("conclusione", "Conclusione trasferimento")),
            ),
            f("dominio", "Dominio", required=True, placeholder="example.com", col=5),
        ],
        "body": """{% if select == 'avvio' %}
<p>Iniziamo oggi la procedura di cambio maintainer del dominio <strong>{{ dominio }}</strong>.<br>
Sarà contattato dalla nostra divisione domini nel caso necessitassero ulteriori informazioni.<br>
Entro {{ 2 if dominio.lower().endswith('.it') else 7 }} giorni il dominio sarà attivo a tutti gli effetti presso Opiquad SPA. Le sarà inviata conferma via email.</p>
{% else %}
<p>con la presente Ti confermiamo che il trasferimento del dominio in oggetto è avvenuto con successo. Consegue l’attivazione dei servizi DNS ad esso connessi.<br><br>
Per la gestione dei DNS e il codice auth-info accedere a https://my.opiquad.it oppure inviare email a support-csi@opiquad.it.</p>
{% endif %}""",
    },
    {
        "id": "e-3",
        "kind": "exclusive",
        "name": "Certificato SSL: rilascio o rinnovo",
        "heading": "CERTIFICATO SSL",
        "subject": "{% if select == 'rilascio' %}Rilascio{% else %}Rinnovo{% endif %} certificato SSL - {{ dominio }}",
        "intro": GREETING_ONLY,
        "fields": [
            f(
                "select",
                "Operazione",
                "select",
                required=True,
                col=5,
                options=opts(("rilascio", "Rilascio SSL"), ("rinnovo", "Rinnovo SSL")),
            ),
            f("dominio", "Dominio", required=True, placeholder="www.example.com", col=5),
            f("data", "Scadenza SSL", "date", required=True, col=4, show_if={"field": "select", "equals": "rinnovo"}),
            f(
                "dcv",
                "DCV fornito dal provider SSL",
                "textarea",
                required=True,
                col=8,
                placeholder="CNAME… / CONTACT EMAIL… / FILE PATH…",
                show_if={"field": "select", "equals": "rinnovo"},
            ),
            {**ALLEGATI, "show_if": {"field": "select", "equals": "rilascio"}},
        ],
        "body": """{% if select == 'rilascio' %}
<p>Il certificato SSL relativo a https://{{ dominio }}/ è stato rilasciato ed è disponibile al link riportato in questa email.</p>
<p><strong>NB: Il certificato SSL è un dato sensibile, assicurati di condividerlo solamente con le persone che devono operare con esso.</strong></p>
{% else %}
<p>In previsione della scadenza del certificato SSL per il dominio {{ dominio }}, vi chiediamo di inserire il seguente record all’interno della corrispondente zona DNS, in questo modo sarà possibile rilasciare il nuovo certificato.<br>
Se dovesse ignorare questo passaggio, dal giorno {{ data | data_it }} il sito risulterà non sicuro.</p>
<br>
<p>{{ dcv | nl2br }}</p>
{% endif %}""",
    },
    {
        "id": "e-4",
        "kind": "exclusive",
        "name": "Comunicazione nuova password",
        "heading": "NUOVA PASSWORD",
        "intro": GREETING_ONLY,
        "remove_commerciale_cc": True,
        "subject": "Comunicazione nuova password",
        "fields": [f("password", "Nuova password", required=True, col=5)],
        "body": """<p>Come richiesto, di seguito è riportata la nuova password del servizio da te indicato. Per motivi di sicurezza ti consigliamo di salvare la password ed eliminare questa email.</p>
<p><strong>Password:</strong> {{ password }}</p>""",
    },
    {
        "id": "e-5",
        "kind": "exclusive",
        "name": "Report MSP mensile",
        "heading": None,
        "intro": GREETING_ONLY,
        "remove_commerciale_cc": True,
        "subject": "{{ oggetto }}",
        "fields": [
            f(
                "oggetto",
                "Oggetto dell'email",
                required=True,
                col=6,
                default="Report MSP {{ mese_precedente }} {{ anno_mese_precedente }} - analisi e aggiornamenti",
            ),
            ALLEGATI,
        ],
        "body": """<p>È disponibile il Report MSP di {{ mese_precedente }} {{ anno_mese_precedente }}, che include l’analisi dettagliata sullo stato dei dispositivi monitorati, eventuali minacce rilevate e gli interventi eseguiti nel mese.</p>
<p>Il nostro team effettua un monitoraggio continuo per garantire la sicurezza e la continuità operativa dei tuoi sistemi.</p>""",
    },
    {
        "id": "e-6",
        "kind": "exclusive",
        "name": "OpiCare patching VM",
        "heading": "OPICARE PATCHING",
        "intro": GREETING_ONLY,
        "remove_commerciale_cc": True,
        "subject": "Comunicazione intervento patching VM",
        "fields": [
            f(
                "assistenza",
                "Tipo di assistenza",
                "select",
                required=True,
                default="standard",
                col=4,
                options=opts(("standard", "Standard"), ("h24", "H24")),
            ),
            f("data", "Data dell'intervento", "date", required=True, col=4),
            f(
                "vm",
                "Macchine virtuali da aggiornare",
                "textarea",
                required=True,
                col=8,
                placeholder="Una VM per riga…",
            ),
        ],
        "body": """<p>Servizio di aggiornamento trimestrale delle macchine virtuali (VM) volto a garantire sicurezza e stabilità dell’infrastruttura.</p>
<p>L’aggiornamento è previsto in data {{ data | data_it }}.<br>
Per procedere, è richiesta conferma scritta rispondendo direttamente a questa email.</p>
{% if assistenza == 'h24' %}<p>L’intervento potrà essere eseguito, a vostra scelta, nella fascia oraria 07:30–22:30, dal lunedì alla domenica. Si segnala che durante l’attività è previsto lo spegnimento del server.</p>
{% else %}<p>L’intervento potrà essere eseguito a vostra scelta nelle seguenti fasce orarie: lunedì–venerdì 08:30–19:00 oppure sabato 09:00–12:30. Si segnala che durante l’attività è previsto lo spegnimento del server.</p>{% endif %}
<p>Il servizio prevede esclusivamente l’esecuzione degli aggiornamenti e l’eventuale riavvio delle macchine. Le verifiche applicative e funzionali successive all’intervento rimangono a vostro carico.</p>
<p>Di seguito le macchine che saranno soggette all’aggiornamento:<br>{{ vm | nl2br }}</p>""",
    },
]


def sync_builtin_services(db: Session) -> int:
    """Inserisce i servizi predefiniti mancanti e completa quelli migrati da MailWriter2.

    Non sovrascrive mai nome, stato o contenuti già personalizzati (template non vuoto).
    Restituisce il numero di servizi creati o completati.
    """
    changed = 0
    for order, spec in enumerate(BUILTIN_SERVICES):
        service = db.get(MailService, spec["id"])
        if service is None:
            service = MailService(id=spec["id"], name=spec["name"], disabled=False)
            db.add(service)
        elif service.body_template:
            continue
        service.kind = spec.get("kind", "standard")
        service.heading = spec.get("heading")
        service.fields = spec["fields"]
        service.body_template = spec["body"].strip()
        service.subject_template = spec.get("subject")
        service.intro = spec.get("intro")
        service.intro_footer = spec.get("intro_footer")
        service.remove_commerciale_cc = spec.get("remove_commerciale_cc", False)
        service.sort_order = order
        service.builtin = True
        changed += 1
    if changed:
        db.commit()
    return changed
