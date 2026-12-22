<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="images/logo-dark.png">
    <img src="images/logo.png" alt="Footman" width="420">
  </picture>
</p>

<p align="center"><i>Smart notifications for Home Assistant</i></p>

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

<p align="center"><a href="README_IT.md">🇮🇹 Leggi in italiano</a></p>

Footman is your household's footman: it keeps an eye on the entities you choose and tells you on **Telegram** and on your **Alexa Echo** devices, writing the message by itself. No more one automation per notification.

> **Status:** v0.2 (development). Morning/evening digests, recipients per rule and AI-written messages are coming in the next releases.

### How it works

1. Install Footman and pick the channels (Telegram recipients, Echo devices).
2. Open **Footman** in the sidebar (administrators only). Filter by category (appliances, doors and windows, safety, alarms, lights, vehicles, batteries, connectivity, people) or by integration, and switch on the entities you care about.
3. Footman recognises the kind of entity and proposes a rule. Open an entity to change it: timings, priority, **details** from the same device to add to the message (e.g. the programme and the estimated end of a dishwasher) and a **value dictionary** for codes the device does not explain.
4. Devices, entities or whole integrations you never want to see can be **excluded**; they stay in the *Excluded* list and can be shown again.

Entities labelled `footman` / `footman_critico` by version 0.1 are imported as rules once, on the first start of 0.2.

| Entity | Notifies when | Example |
|---|---|---|
| Door, window, garage door (`binary_sensor` door/window/garage_door/opening) | open longer than N minutes, then when closed | *Front door has been open for 10 minutes.* |
| Water leak, smoke, gas, CO, tamper | as soon as it trips (**always critical**) and when it clears | *Water leak detected: Sink sensor!* |
| Appliance "running" (`binary_sensor` running) | goes from on to off (stays off for 1 minute); optionally also when it starts | *Cycle finished: Washing machine.*<br>*Started: Dishwasher.* |
| Connectivity (`binary_sensor` connectivity) | down for more than 2 minutes, then when back | *Connection lost: Zigbee dongle.* |
| Battery as `binary_sensor` | goes low | *Battery low: Hallway camera.* |
| Problem (`binary_sensor` problem) | reported / solved | *Problem reported: Service due.* |
| Motion, occupancy, presence | motion detected | *Motion detected: Garage.* |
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
- Hazard alerts (water, smoke, gas, triggered alarm) are critical by default; any rule can be set to critical in the panel.
- The same alert is not repeated within the minimum interval (default 5 minutes), except critical ones.

### Installation

1. Click **Add to Marketplace** above, or open **Settings → Marketplace**, use **Add from link** and paste `https://github.com/ivhazu/ha-footman` (category **Integration**).
2. Install **Footman** and restart Home Assistant.
3. **Settings → Devices & services → Add integration → Footman**.

Requirements: Home Assistant **2025.11** or later. On Home Assistant versions before 2026.11, use HACS the same way (custom repository). For Telegram, the Telegram bot integration set up from the UI (Footman uses its `notify` entities). For Alexa, [Alexa Media Player](https://github.com/alandtse/alexa_media_player) (recommended, announcements with chime) or the core Alexa Devices integration.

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

1. ✅ MVP: automatic rules, Telegram, Alexa, do not disturb, priority
2. ✅ Sidebar panel to pick entities, customise rules, add details, exclude what you never need
3. Recipients per rule, do not disturb per recipient
4. Morning and evening digest, queue for messages held by do not disturb
5. AI-written messages (`ai_task`, any provider configured in HA)
6. Guided migration of existing automations, history, multiple Telegram recipients

---

MIT License · Icon and name inspired by the footmen of the great English houses.
