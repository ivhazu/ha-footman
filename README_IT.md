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

> **Stato:** MVP (v0.1). Il pannello nel menu laterale, i riepiloghi mattutino/serale e i testi generati con l'AI arriveranno nelle prossime versioni.

### Come funziona

1. Installi Footman e scegli i canali (destinatari Telegram, Echo).
2. Footman crea due etichette: `footman` e `footman_critico`.
3. Metti l'etichetta alle entità che ti interessano. Footman capisce che tipo di entità è e applica la regola adatta.

| Entità | Quando avvisa | Esempio |
|---|---|---|
| Porta, finestra, serranda (`binary_sensor` door/window/garage_door/opening) | resta aperta più di N minuti, poi quando si chiude | *Porta ingresso è aperta da 10 minuti.* |
| Perdita d'acqua, fumo, gas, CO, manomissione | appena scatta (**sempre critica**) e quando rientra | *Perdita d'acqua rilevata: Sensore lavandino!* |
| Elettrodomestico "in funzione" (`binary_sensor` running) | passa da acceso a spento (resta spento per 1 minuto); a scelta anche all'avvio, con programma, temperatura e fine prevista letti dallo stesso dispositivo | *Ciclo terminato: Lavatrice.*<br>*Avvio: Forno — Ventilato · 180 °C · 45 min.* |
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
- Sono critiche le notifiche di pericolo (acqua, fumo, gas, allarme scattato) e tutte quelle delle entità con l'etichetta `footman_critico`.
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

1. ✅ MVP: etichette, regole automatiche, Telegram, Alexa, non disturbare, priorità
2. Pannello nel menu laterale per scegliere le entità e personalizzare le regole
3. Riepilogo mattutino e serale, coda delle notifiche trattenute dal non disturbare
4. Testi generati con l'AI (`ai_task`, qualsiasi provider configurato in HA)
5. Migrazione guidata delle automazioni esistenti, storico, più destinatari Telegram

---

Licenza MIT · Icona e nome ispirati ai valletti delle grandi case inglesi.
