<p align="center"><img src="images/footman.png" alt="Footman" width="160"></p>

<h1 align="center">Footman</h1>

<p align="center"><i>Notifiche intelligenti per Home Assistant · Smart notifications for Home Assistant</i></p>

<p align="center">
<a href="#italiano">Italiano</a> · <a href="#english">English</a>
</p>

---

## Italiano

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
| Elettrodomestico "in funzione" (`binary_sensor` running) | passa da acceso a spento | *Ciclo terminato: Lavatrice.* |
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

1. HACS → menu ⋮ → **Repository personalizzati** → `https://github.com/ivhazu/ha-footman`, categoria **Integrazione**.
2. Installa **Footman** e riavvia Home Assistant.
3. **Impostazioni → Dispositivi e servizi → Aggiungi integrazione → Footman**.

Requisiti: Home Assistant **2025.11** o successivo. Per Telegram, l'integrazione Telegram bot configurata da interfaccia (Footman usa le sue entità `notify`). Per Alexa, [Alexa Media Player](https://github.com/alandtse/alexa_media_player) (consigliato, annunci con il gong) oppure l'integrazione ufficiale Alexa Devices.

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

## English

Footman is your household's footman: it keeps an eye on the entities you choose and tells you on **Telegram** and on your **Alexa Echo** devices, writing the message by itself. No more one automation per notification.

> **Status:** MVP (v0.1). The sidebar panel, morning/evening digests and AI-written messages are coming in the next releases.

### How it works

1. Install Footman and pick the channels (Telegram recipients, Echo devices).
2. Footman creates two labels: `footman` and `footman_critico` (critical).
3. Add the label to the entities you care about. Footman recognises the kind of entity and applies the right rule.

| Entity | Notifies when | Example |
|---|---|---|
| Door, window, garage door (`binary_sensor` door/window/garage_door/opening) | open longer than N minutes, then when closed | *Front door has been open for 10 minutes.* |
| Water leak, smoke, gas, CO, tamper | as soon as it trips (**always critical**) and when it clears | *Water leak detected: Sink sensor!* |
| Appliance "running" (`binary_sensor` running) | goes from on to off | *Cycle finished: Washing machine.* |
| Switches, lights, plugs, other `binary_sensor` | on / off | *Sprinkler: on.* |
| People and trackers | arrives home / leaves | *Andrea is home.* |
| Battery (`sensor` battery) | drops below the threshold (once) | *Low battery: Door sensor at 14%.* |
| Alarm (`alarm_control_panel`) | state change; **critical** when triggered | *Alarm triggered: Panel!* |
| Doorbell (`event` doorbell) and other events | every event | *Someone rang: Gate.* |
| Any other entity | state change | *Dishwasher: Finished.* |
| All | not responding for N minutes, then when back | *Plug has not responded for 10 minutes.* |

Messages are available in Italian and English.

### Priority and do not disturb

- **Telegram** always receives everything, also at night (your phone has its own quiet mode).
- **Echo** devices honour the do-not-disturb window (default 22:30–07:30), except for **critical** notifications.
- Hazard alerts (water, smoke, gas, triggered alarm) and every alert from entities labelled `footman_critico` are critical.
- The same alert is not repeated within the minimum interval (default 5 minutes), except critical ones.

### Installation

1. HACS → ⋮ menu → **Custom repositories** → `https://github.com/ivhazu/ha-footman`, category **Integration**.
2. Install **Footman** and restart Home Assistant.
3. **Settings → Devices & services → Add integration → Footman**.

Requirements: Home Assistant **2025.11** or later. For Telegram, the Telegram bot integration set up from the UI (Footman uses its `notify` entities). For Alexa, [Alexa Media Player](https://github.com/alandtse/alexa_media_player) (recommended, announcements with chime) or the core Alexa Devices integration.

### Entities and actions

| | |
|---|---|
| `switch.footman_telegram`, `switch.footman_alexa` | turn a channel on or off |
| `switch.footman_alexa_do_not_disturb` | turn the Echo quiet window on or off |
| `sensor.footman_last_notification` | last message, with channels and skip reasons |
| `sensor.footman_notifications_today` | notifications sent today |
| `sensor.footman_watched_entities` | how many entities Footman follows, with the list |
| `footman.send` | send a free-text message (optional priority and channels) |
| `footman.test` | send a test notification |

Every delivery also fires the `footman_notification_sent` event.

### Roadmap

1. ✅ MVP: labels, automatic rules, Telegram, Alexa, do not disturb, priority
2. Sidebar panel to pick entities and customise rules
3. Morning and evening digest, queue for messages held by do not disturb
4. AI-written messages (`ai_task`, any provider configured in HA)
5. Guided migration of existing automations, history, multiple Telegram recipients

---

MIT License · Icon and name inspired by the footmen of the great English houses.
