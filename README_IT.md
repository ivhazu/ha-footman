<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="images/logo-dark.png">
    <img src="images/logo.png" alt="Footman" width="420">
  </picture>
</p>

<p align="center"><i>Notifiche intelligenti per Home Assistant</i></p>

<p align="center">
  <a href="https://github.com/ivhazu/ha-footman/releases"><img alt="Release" src="https://img.shields.io/github/v/release/ivhazu/ha-footman?style=flat-square"></a>
  <a href="LICENSE"><img alt="License" src="https://img.shields.io/github/license/ivhazu/ha-footman?style=flat-square"></a>
  <img alt="Home Assistant" src="https://img.shields.io/badge/Home%20Assistant-2025.11%2B-41BDF5?style=flat-square&logo=homeassistant&logoColor=white">
  <a href="https://github.com/ivhazu/ha-footman/actions/workflows/validate.yml"><img alt="Validate" src="https://img.shields.io/github/actions/workflow/status/ivhazu/ha-footman/validate.yml?branch=main&label=validate&style=flat-square"></a>
  <a href="https://github.com/ivhazu/ha-footman/actions/workflows/tests.yml"><img alt="Tests" src="https://img.shields.io/github/actions/workflow/status/ivhazu/ha-footman/tests.yml?branch=main&label=tests&style=flat-square"></a>
</p>

<p align="center">
  <a href="https://my.home-assistant.io/redirect/hacs_repository/?owner=ivhazu&repository=ha-footman&category=integration"><img alt="Add to Marketplace" src="https://img.shields.io/badge/Add%20to-Marketplace-41BDF5?style=for-the-badge&logo=homeassistant&logoColor=white"></a>
</p>

<p align="center"><a href="README.md">🇬🇧 Read in English</a></p>

Footman è il valletto di casa: tiene d'occhio le entità che scegli e ti avvisa su **Telegram** e sugli **Echo di Alexa**, scrivendo il messaggio da solo. Niente più un'automazione per ogni notifica.

> **Stato:** v0.2 (in sviluppo). I riepiloghi mattutino/serale, i destinatari per regola e i testi generati con l'AI arriveranno nelle prossime versioni.

### Come funziona

1. Installi Footman e scegli i canali (destinatari Telegram, Echo).
2. Apri **Footman** nel menu laterale (solo amministratori). Filtra per categoria (elettrodomestici, porte e finestre, sicurezza, allarmi, luci, veicoli, batterie, connettività, persone) o per integrazione e accendi le entità che ti interessano.
3. Footman capisce che tipo di entità è e propone una regola. Apri l'entità per cambiarla: tempi, priorità, **dettagli** dello stesso dispositivo da aggiungere al messaggio (per esempio il programma e la fine stimata della lavastoviglie) e un **dizionario dei valori** per i codici che il dispositivo non spiega.
4. I dispositivi, le entità o le intere integrazioni che non vuoi mai vedere si possono **escludere**: restano nell'elenco *Esclusi* e si possono rimostrare.

Le entità con le etichette `footman` / `footman_critico` della versione 0.1 vengono importate come regole una sola volta, al primo avvio della 0.2.

| Entità | Quando avvisa | Esempio |
|---|---|---|
| Porta, finestra, serranda (`binary_sensor` door/window/garage_door/opening) | resta aperta più di N minuti, poi quando si chiude | *Porta ingresso è aperta da 10 minuti.* |
| Perdita d'acqua, fumo, gas, CO, manomissione | appena scatta (**sempre critica**) e quando rientra | *Perdita d'acqua rilevata: Sensore lavandino!* |
| Elettrodomestico "in funzione" (`binary_sensor` running) | passa da acceso a spento (resta spento per 1 minuto); a scelta anche all'avvio | *Ciclo terminato: Lavatrice.*<br>*Avvio: Lavastoviglie.* |
| Connettività (`binary_sensor` connectivity) | assente da più di 2 minuti, poi quando torna | *Connessione persa: Dongle Zigbee.* |
| Batteria come `binary_sensor` | si scarica | *Batteria scarica: Telecamera atrio.* |
| Problema (`binary_sensor` problem) | segnalato / risolto | *Problema segnalato: Tagliando.* |
| Movimento, occupazione, presenza | movimento rilevato | *Movimento rilevato: Garage.* |
| Interruttori, luci, prese, altri `binary_sensor` | acceso / spento | *Irrigatore: acceso.* |
| Persone e tracker | arriva a casa / esce | *Andrea è a casa.* |
| Batteria (`sensor` battery) | scende sotto la soglia (una volta) | *Batteria bassa: Sensore porta al 14%.* |
| Allarme (`alarm_control_panel`) | cambio di stato; **critica** se scatta | *Allarme in corso: Centrale!* |
| Campanello (`event` doorbell) e altri eventi | a ogni evento | *Hanno suonato: Cancellino.* |
| Qualsiasi altra entità | cambio di stato | *Lavastoviglie: Finished.* |
| Tutte | non risponde da N minuti, poi quando torna | *Presa non risponde da 10 minuti.* |

### Priorità e non disturbare

- **Telegram** riceve sempre tutto, anche di notte (il telefono ha già il suo silenzioso).
- Gli **Echo** rispettano la fascia di non disturbare (predefinita 22:30–07:30), tranne le notifiche **critiche**.
- Le notifiche di pericolo (acqua, fumo, gas, allarme scattato) sono critiche per impostazione predefinita; ogni regola si può rendere critica dal pannello.
- Lo stesso avviso non si ripete prima dell'intervallo minimo scelto (predefinito 5 minuti), tranne le critiche.

### Installazione

1. Premi **Add to Marketplace** qui sopra, oppure apri **Impostazioni → Marketplace**, usa **Aggiungi da link** e incolla `https://github.com/ivhazu/ha-footman` (categoria **Integrazione**).
2. Installa **Footman** e riavvia Home Assistant.
3. **Impostazioni → Dispositivi e servizi → Aggiungi integrazione → Footman**.

Requisiti: Home Assistant **2025.11** o successivo. Sulle versioni precedenti alla 2026.11 si usa HACS allo stesso modo (repository personalizzato). Per Telegram, l'integrazione Telegram bot configurata da interfaccia (Footman usa le sue entità `notify`). Per Alexa, [Alexa Media Player](https://github.com/alandtse/alexa_media_player) (consigliato, annunci con il gong) oppure l'integrazione ufficiale Alexa Devices.

### Entità e servizi

| | |
|---|---|
| `switch.footman_telegram`, `switch.footman_alexa` | attiva/disattiva un canale |
| `switch.footman_non_disturbare_alexa` | attiva/disattiva la fascia di silenzio degli Echo |
| `sensor.footman_ultima_notifica` | ultimo messaggio, con canali e motivi di eventuali esclusioni |
| `sensor.footman_notifiche_di_oggi` | quante notifiche oggi |
| `sensor.footman_entita_sorvegliate` | quante entità segue Footman, con l'elenco |
| `footman.send` | invia un messaggio libero (priorità e canali facoltativi) |
| `footman.test` | invia una notifica di prova |

Ogni consegna genera anche l'evento `footman_notification_sent`.

### Roadmap

1. ✅ MVP: regole automatiche, Telegram, Alexa, non disturbare, priorità
2. ✅ Pannello nel menu laterale per scegliere le entità, personalizzare le regole, aggiungere dettagli, escludere ciò che non serve
3. Destinatari per regola, non disturbare per destinatario
4. Riepilogo mattutino e serale, coda delle notifiche trattenute dal non disturbare
5. Testi generati con l'AI (`ai_task`, qualsiasi provider configurato in HA)
6. Migrazione guidata delle automazioni esistenti, storico, più destinatari Telegram

---

Licenza MIT · Icona e nome ispirati ai valletti delle grandi case inglesi.
