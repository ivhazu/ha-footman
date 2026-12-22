// Footman: the sidebar panel. Plain custom element, no build step.

const STRINGS = {
  it: {
    tabs: { entities: "Entità", recipients: "Destinatari", digests: "Riepiloghi", messages: "Messaggi" },
    soon: "in arrivo",
    search: "Cerca per nome o entity_id",
    allIntegrations: "Tutte le integrazioni",
    excludeIntegration: "Escludi integrazione",
    includeIntegration: "Mostra di nuovo l'integrazione",
    cats: {
      watched: "Sorvegliate", all: "Tutte", appliances: "Elettrodomestici", openings: "Porte e finestre",
      safety: "Sicurezza", alarms: "Allarmi", lights: "Luci", vehicles: "Veicoli", batteries: "Batterie",
      connectivity: "Connettività", people: "Persone", excluded: "Esclusi",
    },
    noDevice: "Senza dispositivo",
    excludeDevice: "Escludi dispositivo",
    includeDevice: "Mostra di nuovo",
    excludeEntity: "Escludi entità",
    includeEntity: "Mostra di nuovo",
    watch: "Sorveglia",
    critical: "Critica",
    empty: "Nessuna entità corrisponde ai filtri.",
    more: (n) => `Mostra altri ${n} dispositivi`,
    loading: "Caricamento…",
    count: (shown, watched) => `${shown} entità · ${watched} sorvegliate`,
    excludedIntegrations: "Integrazioni escluse",
    kinds: {
      opening: "Apertura", hazard: "Pericolo", running: "Elettrodomestico", connectivity: "Connessione",
      battery_low: "Batteria", battery: "Batteria", problem: "Problema", motion: "Movimento",
      toggle: "Acceso/spento", person: "Persona", alarm: "Allarme", doorbell: "Campanello",
      event: "Evento", generic: "Valore",
    },
    back: "Torna alle entità",
    test: "Invia prova",
    save: "Salva",
    saved: "Salvata",
    remove: "Smetti di sorvegliare",
    when: "Quando avvisare",
    proposed: (kind) => `Proposta per il tipo di entità (${kind}). Puoi cambiarla.`,
    finishPre: "Fine ciclo, quando resta spento per",
    seconds: "secondi",
    minutes: "minuti",
    startNotice: "Anche all'avvio, una volta per ciclo",
    openPre: "Se resta aperta per",
    connPre: "Se la connessione manca per",
    batteryPre: "Batteria bassa sotto il",
    everyChange: {
      hazard: "Appena scatta, e quando la situazione rientra.",
      battery_low: "Quando segnala batteria scarica.",
      problem: "Quando segnala un problema, e quando è risolto.",
      motion: "A ogni movimento rilevato.",
      toggle: "A ogni accensione e spegnimento.",
      person: "Quando arriva a casa e quando esce.",
      alarm: "A ogni cambio di stato; subito se scatta.",
      doorbell: "A ogni squillo.",
      event: "A ogni evento.",
      generic: "A ogni cambio di valore.",
    },
    unavailablePre: "Se non risponde per",
    priority: "Priorità",
    prioNormal: "Normale",
    prioCritical: "Critica",
    prioDigest: "Solo riepilogo",
    prioHint: "Le critiche arrivano sugli Echo anche durante il non disturbare.",
    details: "Dettagli da includere",
    detailsHint: "Altre entità dello stesso dispositivo: il loro valore finisce nel messaggio.",
    noSiblings: "Il dispositivo non ha altre entità.",
    now: "adesso",
    dictionary: "Dizionario dei valori",
    optional: "facoltativo",
    dictHint: "Per i codici che il dispositivo non spiega: il valore a sinistra diventa il testo a destra.",
    raw: "Valore",
    label: "Testo",
    add: "+ Aggiungi",
    suggestions: "Valori noti:",
    who: "A chi",
    whoHint: "Per ora tutti i canali attivi. La scelta dei destinatari arriva nella prossima versione.",
    preview: "Anteprima",
    previewEmpty: "L'entità non ha uno stato: nessuna anteprima.",
    events: { start: "Avvio", finish: "Fine ciclo", open: "Aperta", on: "Attivo", off: "Disconnessa", low: "Batteria bassa", home: "Arrivo", triggered: "Allarme", ring: "Squillo", change: "Cambio" },
    ai: "Testo scritto dall'AI",
    aiSoon: "Arriva in una prossima versione.",
    sent: "Prova inviata",
    notSent: "Prova non consegnata",
    error: "Errore",
  },
  en: {
    tabs: { entities: "Entities", recipients: "Recipients", digests: "Digests", messages: "Messages" },
    soon: "coming soon",
    search: "Search by name or entity_id",
    allIntegrations: "All integrations",
    excludeIntegration: "Exclude integration",
    includeIntegration: "Show integration again",
    cats: {
      watched: "Watched", all: "All", appliances: "Appliances", openings: "Doors and windows",
      safety: "Safety", alarms: "Alarms", lights: "Lights", vehicles: "Vehicles", batteries: "Batteries",
      connectivity: "Connectivity", people: "People", excluded: "Excluded",
    },
    noDevice: "No device",
    excludeDevice: "Exclude device",
    includeDevice: "Show again",
    excludeEntity: "Exclude entity",
    includeEntity: "Show again",
    watch: "Watch",
    critical: "Critical",
    empty: "No entity matches the filters.",
    more: (n) => `Show ${n} more devices`,
    loading: "Loading…",
    count: (shown, watched) => `${shown} entities · ${watched} watched`,
    excludedIntegrations: "Excluded integrations",
    kinds: {
      opening: "Opening", hazard: "Hazard", running: "Appliance", connectivity: "Connectivity",
      battery_low: "Battery", battery: "Battery", problem: "Problem", motion: "Motion",
      toggle: "On/off", person: "Person", alarm: "Alarm", doorbell: "Doorbell",
      event: "Event", generic: "Value",
    },
    back: "Back to entities",
    test: "Send test",
    save: "Save",
    saved: "Saved",
    remove: "Stop watching",
    when: "When to notify",
    proposed: (kind) => `Proposed for this kind of entity (${kind}). You can change it.`,
    finishPre: "Cycle finished, when off for",
    seconds: "seconds",
    minutes: "minutes",
    startNotice: "Also at the start, once per cycle",
    openPre: "If left open for",
    connPre: "If disconnected for",
    batteryPre: "Low battery below",
    everyChange: {
      hazard: "As soon as it triggers, and when it clears.",
      battery_low: "When it reports a low battery.",
      problem: "When it reports a problem, and when it is solved.",
      motion: "Every time motion is detected.",
      toggle: "Every time it turns on or off.",
      person: "When they arrive home and when they leave.",
      alarm: "On every change; at once when triggered.",
      doorbell: "On every ring.",
      event: "On every event.",
      generic: "On every change of value.",
    },
    unavailablePre: "If it stops responding for",
    priority: "Priority",
    prioNormal: "Normal",
    prioCritical: "Critical",
    prioDigest: "Digest only",
    prioHint: "Critical notifications reach the Echo devices during do not disturb too.",
    details: "Details to include",
    detailsHint: "Other entities of the same device: their value goes into the message.",
    noSiblings: "The device has no other entities.",
    now: "now",
    dictionary: "Value dictionary",
    optional: "optional",
    dictHint: "For codes the device does not explain: the value on the left becomes the text on the right.",
    raw: "Value",
    label: "Text",
    add: "+ Add",
    suggestions: "Known values:",
    who: "Who",
    whoHint: "All enabled channels for now. Choosing recipients comes in the next version.",
    preview: "Preview",
    previewEmpty: "The entity has no state: no preview.",
    events: { start: "Start", finish: "Cycle finished", open: "Left open", on: "Active", off: "Disconnected", low: "Low battery", home: "Arrival", triggered: "Alarm", ring: "Ring", change: "Change" },
    ai: "Text written by AI",
    aiSoon: "Coming in a later version.",
    sent: "Test sent",
    notSent: "Test not delivered",
    error: "Error",
  },
};

const CATEGORIES = [
  "watched", "all", "appliances", "openings", "safety", "alarms", "lights",
  "vehicles", "batteries", "connectivity", "people", "excluded",
];
const PAGE_GROUPS = 60;

const esc = (value) =>
  String(value ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);

const STYLE = `
:host { display: block; min-height: 100vh; background: var(--primary-background-color); color: var(--primary-text-color);
  font-family: var(--paper-font-body1_-_font-family, Roboto, system-ui, sans-serif); }
* { box-sizing: border-box; }
button, input, select { font: inherit; color: inherit; }
header { position: sticky; top: 0; z-index: 2; display: flex; align-items: center; gap: 8px; height: var(--header-height, 56px);
  padding: 0 12px; background: var(--app-header-background-color, var(--primary-color)); color: var(--app-header-text-color, #fff);
  border-bottom: var(--app-header-border-bottom, none); }
header h1 { margin: 0 0 0 4px; font-size: 20px; font-weight: 400; flex: 1; min-width: 0; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
header .sub { display: block; font-size: 12px; opacity: .75; font-family: ui-monospace, monospace; }
.tabs { display: flex; gap: 4px; padding: 0 16px; border-bottom: 1px solid var(--divider-color); background: var(--card-background-color, var(--ha-card-background)); overflow-x: auto; }
.tab { height: 48px; padding: 0 16px; border: 0; background: none; border-bottom: 2px solid transparent; color: var(--secondary-text-color); cursor: pointer; white-space: nowrap; }
.tab.active { color: var(--primary-color); border-bottom-color: var(--primary-color); }
.tab[disabled] { cursor: default; opacity: .6; }
.tab small { font-size: 11px; margin-left: 4px; }
main { max-width: 1180px; margin: 0 auto; padding: 16px; }
.bar { display: flex; flex-wrap: wrap; gap: 8px; align-items: center; margin-bottom: 12px; }
.bar input[type=search] { flex: 1 1 260px; height: 44px; padding: 0 14px; border-radius: 8px; border: 1px solid var(--divider-color);
  background: var(--card-background-color, var(--ha-card-background)); }
select { height: 44px; padding: 0 10px; border-radius: 8px; border: 1px solid var(--divider-color); background: var(--card-background-color, var(--ha-card-background)); max-width: 100%; }
.chips { display: flex; flex-wrap: wrap; gap: 8px; margin-bottom: 12px; }
.chip { height: 36px; padding: 0 14px; border-radius: 18px; border: 1px solid var(--divider-color); background: transparent; cursor: pointer; font-size: 14px; }
.chip.on { border-color: var(--primary-color); background: rgba(var(--rgb-primary-color, 3,169,244), .15); color: var(--primary-color); }
.chip .n { opacity: .7; margin-left: 4px; font-size: 12px; }
.count { font-size: 13px; color: var(--secondary-text-color); margin: 4px 2px 12px; }
.card { background: var(--card-background-color, var(--ha-card-background)); border: 1px solid var(--divider-color);
  border-radius: var(--ha-card-border-radius, 12px); margin-bottom: 12px; overflow: hidden; }
.group-head { display: flex; align-items: center; gap: 8px; padding: 10px 12px 10px 16px; border-bottom: 1px solid var(--divider-color); }
.group-head .title { flex: 1; min-width: 0; font-weight: 500; }
.group-head .title small { display: block; font-weight: 400; font-size: 12px; color: var(--secondary-text-color); }
.link { border: 0; background: none; color: var(--primary-color); cursor: pointer; min-height: 36px; padding: 0 8px; font-size: 13px; border-radius: 6px; }
.link:hover { background: rgba(var(--rgb-primary-color, 3,169,244), .1); }
.row { display: grid; grid-template-columns: minmax(0, 1fr) auto auto auto; align-items: center; gap: 12px; padding: 6px 8px 6px 16px; min-height: 56px; border-top: 1px solid var(--divider-color); }
.row:first-of-type { border-top: 0; }
.row .main { min-width: 0; cursor: pointer; }
.row .name { white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.row .id { font-size: 12px; color: var(--secondary-text-color); font-family: ui-monospace, monospace; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.badge { font-size: 12px; padding: 2px 8px; border-radius: 10px; background: rgba(127,127,127,.15); color: var(--secondary-text-color); white-space: nowrap; }
.badge.crit { background: rgba(var(--rgb-error-color, 219,68,55), .18); color: var(--error-color); }
.state { font-size: 13px; color: var(--secondary-text-color); white-space: nowrap; max-width: 140px; overflow: hidden; text-overflow: ellipsis; }
.switch { position: relative; width: 44px; height: 44px; display: inline-flex; align-items: center; justify-content: center; cursor: pointer; }
.switch input { position: absolute; opacity: 0; width: 100%; height: 100%; margin: 0; cursor: pointer; }
.switch span { width: 36px; height: 20px; border-radius: 10px; background: var(--switch-unchecked-track-color, #9e9e9e); position: relative; transition: background .15s; }
.switch span::after { content: ""; position: absolute; top: 2px; left: 2px; width: 16px; height: 16px; border-radius: 50%; background: #fff; transition: transform .15s; }
.switch input:checked + span { background: var(--primary-color); }
.switch input:checked + span::after { transform: translateX(16px); }
.switch input:focus-visible + span { outline: 2px solid var(--primary-color); outline-offset: 2px; }
.icon-btn { width: 40px; height: 40px; border: 0; background: none; border-radius: 50%; cursor: pointer; color: var(--secondary-text-color); display: inline-flex; align-items: center; justify-content: center; }
.icon-btn:hover { background: rgba(127,127,127,.15); }
.empty { padding: 32px; text-align: center; color: var(--secondary-text-color); }
.more { width: 100%; height: 44px; border: 1px dashed var(--divider-color); background: none; border-radius: 8px; color: var(--primary-color); cursor: pointer; }
.layout { display: flex; flex-wrap: wrap; gap: 16px; align-items: flex-start; }
.layout > .left { flex: 999 1 520px; min-width: 0; display: flex; flex-direction: column; gap: 16px; }
.layout > .right { flex: 1 1 320px; min-width: 0; display: flex; flex-direction: column; gap: 16px; position: sticky; top: calc(var(--header-height, 56px) + 16px); }
section.card { padding: 16px 20px; margin: 0; display: flex; flex-direction: column; gap: 10px; }
section h2 { margin: 0; font-size: 16px; font-weight: 500; }
section h2 small { font-weight: 400; font-size: 12px; color: var(--secondary-text-color); margin-left: 6px; }
.hint { margin: 0; font-size: 13px; color: var(--secondary-text-color); line-height: 1.45; }
label.line { display: flex; flex-wrap: wrap; align-items: center; gap: 10px; min-height: 44px; font-size: 14px; }
input[type=checkbox] { width: 20px; height: 20px; accent-color: var(--primary-color); margin: 0; }
input[type=number], input.text { height: 36px; border-radius: 6px; border: 1px solid var(--divider-color); background: var(--primary-background-color); padding: 0 8px; }
input[type=number] { width: 76px; }
.seg { display: inline-flex; border: 1px solid var(--divider-color); border-radius: 8px; overflow: hidden; width: fit-content; max-width: 100%; flex-wrap: wrap; }
.seg button { height: 40px; padding: 0 16px; border: 0; background: none; cursor: pointer; border-left: 1px solid var(--divider-color); }
.seg button:first-child { border-left: 0; }
.seg button[aria-checked=true] { background: rgba(var(--rgb-primary-color, 3,169,244), .18); color: var(--primary-color); }
.seg button[disabled] { cursor: default; opacity: .55; }
.detail { display: grid; grid-template-columns: 28px minmax(0, 1fr) minmax(0, auto); align-items: center; gap: 10px; min-height: 48px; border-top: 1px solid var(--divider-color); font-size: 14px; cursor: pointer; }
.detail:first-of-type { border-top: 0; }
.detail .v { font-size: 13px; color: var(--secondary-text-color); text-align: right; max-width: 200px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.dict { display: grid; grid-template-columns: minmax(0, 1fr) 18px minmax(0, 1.4fr) 40px; gap: 8px; align-items: center; }
.dict input.text { width: 100%; }
.sugg { display: flex; flex-wrap: wrap; gap: 6px; align-items: center; font-size: 13px; color: var(--secondary-text-color); }
.sugg button { height: 30px; padding: 0 10px; border-radius: 15px; border: 1px dashed var(--divider-color); background: none; cursor: pointer; font-family: ui-monospace, monospace; font-size: 12px; }
.bubble { background: rgba(var(--rgb-primary-color, 3,169,244), .12); border-radius: 12px 12px 12px 4px; padding: 10px 14px; font-size: 14px; line-height: 1.45; }
.ev { font-size: 12px; color: var(--secondary-text-color); }
.btn { height: 40px; padding: 0 16px; border-radius: 8px; border: 1px solid currentColor; background: none; cursor: pointer; white-space: nowrap; }
.btn.primary { background: var(--app-header-text-color, #fff); color: var(--app-header-background-color, var(--primary-color)); border-color: transparent; font-weight: 500; }
.btn.danger { color: var(--error-color); border-color: var(--error-color); background: none; }
.toast { position: fixed; left: 50%; bottom: 24px; transform: translateX(-50%); background: #323232; color: #fff; padding: 12px 20px; border-radius: 8px; font-size: 14px; z-index: 5; box-shadow: 0 2px 8px rgba(0,0,0,.4); }
.muted { opacity: .6; }
.actions { display: flex; flex-wrap: wrap; gap: 8px; }
.show-narrow { display: none; }
@media (max-width: 600px) {
  main { padding: 12px 8px; }
  .row { grid-template-columns: minmax(0, 1fr) auto auto; }
  .row .state { display: none; }
  header .hide-narrow { display: none; }
  .show-narrow { display: inline-block; }
  .detail { grid-template-columns: 28px minmax(0, 1fr); padding: 6px 0; }
  .detail .v { grid-column: 2; text-align: left; max-width: none; }
}
`;

const ICONS = {
  back: '<svg width="24" height="24" viewBox="0 0 24 24" aria-hidden="true"><path fill="currentColor" d="M20 11H7.83l5.59-5.59L12 4l-8 8 8 8 1.41-1.41L7.83 13H20v-2z"/></svg>',
  hide: '<svg width="20" height="20" viewBox="0 0 24 24" aria-hidden="true"><path fill="currentColor" d="M11.83 9 15 12.16V12a3 3 0 0 0-3-3h-.17m-4.3.8 1.55 1.55c-.05.21-.08.42-.08.65a3 3 0 0 0 3 3c.22 0 .44-.03.65-.08l1.55 1.55c-.67.33-1.41.53-2.2.53a5 5 0 0 1-5-5c0-.79.2-1.53.53-2.2M2 4.27l2.28 2.28.45.45C3.08 8.3 1.78 10 1 12c1.73 4.39 6 7.5 11 7.5 1.55 0 3.03-.3 4.38-.84l.43.42L19.73 22 21 20.73 3.27 3M12 7a5 5 0 0 1 5 5c0 .64-.13 1.26-.36 1.82l2.93 2.93c1.5-1.25 2.7-2.89 3.43-4.75-1.73-4.39-6-7.5-11-7.5-1.4 0-2.74.25-4 .7l2.17 2.15C10.74 7.13 11.35 7 12 7z"/></svg>',
  show: '<svg width="20" height="20" viewBox="0 0 24 24" aria-hidden="true"><path fill="currentColor" d="M12 9a3 3 0 1 0 0 6 3 3 0 0 0 0-6m0 8a5 5 0 1 1 0-10 5 5 0 0 1 0 10m0-12.5C7 4.5 2.73 7.61 1 12c1.73 4.39 6 7.5 11 7.5s9.27-3.11 11-7.5c-1.73-4.39-6-7.5-11-7.5z"/></svg>',
  del: '<svg width="20" height="20" viewBox="0 0 24 24" aria-hidden="true"><path fill="currentColor" d="M19 6.41 17.59 5 12 10.59 6.41 5 5 6.41 10.59 12 5 17.59 6.41 19 12 13.41 17.59 19 19 17.59 13.41 12z"/></svg>',
};

class FootmanPanel extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    this._view = "list";
    this._category = null;
    this._search = "";
    this._integration = "";
    this._limit = PAGE_GROUPS;
    this._data = null;
    this._edit = null;
    this._previewTimer = null;
    this._rendered = false;
  }

  set hass(hass) {
    const first = !this._hass;
    this._hass = hass;
    if (first) {
      this._t = (hass.language || "en").startsWith("it") ? STRINGS.it : STRINGS.en;
      this._render();
      this._load();
    }
    const menu = this.shadowRoot.querySelector("ha-menu-button");
    if (menu) menu.hass = hass;
  }

  set narrow(value) {
    this._narrow = value;
    const menu = this.shadowRoot.querySelector("ha-menu-button");
    if (menu) menu.narrow = value;
  }

  set panel(value) {
    this._panel = value;
  }

  async _ws(type, extra = {}) {
    return this._hass.callWS({ type, ...extra });
  }

  async _load() {
    try {
      this._data = await this._ws("footman/entities");
      if (this._category === null) {
        this._category = this._data.entities.some((e) => e.rule && e.rule.enabled) ? "watched" : "all";
      }
    } catch (err) {
      this._error = err.message || String(err);
    }
    if (this._view === "list") this._render();
  }

  _toast(text) {
    const old = this.shadowRoot.querySelector(".toast");
    if (old) old.remove();
    const el = document.createElement("div");
    el.className = "toast";
    el.setAttribute("role", "status");
    el.textContent = text;
    this.shadowRoot.appendChild(el);
    setTimeout(() => el.remove(), 3500);
  }

  // ---------------------------------------------------------------- list

  _visible(entity) {
    const cat = this._category;
    if (cat === "excluded") return entity.excluded;
    if (entity.excluded) return false;
    if (cat === "watched") return !!(entity.rule && entity.rule.enabled);
    if (cat === "all") return true;
    return entity.categories.includes(cat);
  }

  _filtered() {
    if (!this._data) return [];
    const q = this._search.trim().toLowerCase();
    return this._data.entities.filter((e) => {
      if (this._integration && e.integration !== this._integration) return false;
      if (q && !e.name.toLowerCase().includes(q) && !e.entity_id.includes(q) && !(e.device_name || "").toLowerCase().includes(q)) return false;
      return this._visible(e);
    });
  }

  _countFor(cat) {
    const saved = this._category;
    this._category = cat;
    const n = this._data.entities.filter((e) => (!this._integration || e.integration === this._integration) && this._visible(e)).length;
    this._category = saved;
    return n;
  }

  _render() {
    const t = this._t;
    if (!this._rendered) {
      this.shadowRoot.innerHTML = `<style>${STYLE}</style><div id="root"></div>`;
      this.shadowRoot.addEventListener("click", (ev) => this._onClick(ev));
      this.shadowRoot.addEventListener("input", (ev) => this._onInput(ev));
      this.shadowRoot.addEventListener("change", (ev) => this._onChange(ev));
      this.shadowRoot.addEventListener("keydown", (ev) => {
        const el = ev.target;
        if ((ev.key === "Enter" || ev.key === " ") && el.getAttribute && el.getAttribute("role") === "button") {
          ev.preventDefault();
          el.click();
        }
      });
      this._rendered = true;
    }
    const root = this.shadowRoot.getElementById("root");
    root.innerHTML = this._view === "rule" ? this._ruleHtml() : this._listShellHtml();
    const menu = root.querySelector("ha-menu-button");
    if (menu) {
      menu.hass = this._hass;
      menu.narrow = this._narrow;
    }
    if (this._view === "list") this._renderList();
  }

  _listShellHtml() {
    const t = this._t;
    const tabs = ["entities", "recipients", "digests", "messages"]
      .map((k, i) => i === 0
        ? `<button class="tab active" type="button" aria-current="page">${esc(t.tabs[k])}</button>`
        : `<button class="tab" type="button" disabled>${esc(t.tabs[k])}<small>(${esc(t.soon)})</small></button>`)
      .join("");
    return `
      <header><ha-menu-button></ha-menu-button><h1>Footman</h1></header>
      <nav class="tabs">${tabs}</nav>
      <main>
        <div class="bar">
          <input type="search" id="search" placeholder="${esc(t.search)}" aria-label="${esc(t.search)}" value="${esc(this._search)}">
          <select id="integration" aria-label="${esc(t.allIntegrations)}"></select>
          <span id="int-action"></span>
        </div>
        <div class="chips" id="chips" role="toolbar"></div>
        <div class="count" id="count" aria-live="polite"></div>
        <div id="list">${this._data || this._error ? "" : `<div class="empty">${esc(t.loading)}</div>`}</div>
      </main>`;
  }

  _renderList() {
    const t = this._t;
    const root = this.shadowRoot;
    if (this._error) {
      root.getElementById("list").innerHTML = `<div class="empty">${esc(t.error)}: ${esc(this._error)}</div>`;
      return;
    }
    if (!this._data) return;
    const data = this._data;

    // Integration filter.
    const used = [...new Set(data.entities.map((e) => e.integration).filter(Boolean))]
      .map((d) => [d, data.integrations[d] || d])
      .sort((a, b) => a[1].localeCompare(b[1]));
    const select = root.getElementById("integration");
    select.innerHTML = `<option value="">${esc(t.allIntegrations)}</option>` +
      used.map(([d, n]) => `<option value="${esc(d)}"${d === this._integration ? " selected" : ""}>${esc(n)}${data.excluded.integrations.includes(d) ? " ⊘" : ""}</option>`).join("");
    const intExcluded = this._integration && data.excluded.integrations.includes(this._integration);
    root.getElementById("int-action").innerHTML = this._integration
      ? `<button class="link" type="button" data-action="exclude" data-target="integration" data-id="${esc(this._integration)}" data-value="${intExcluded ? "0" : "1"}">${esc(intExcluded ? t.includeIntegration : t.excludeIntegration)}</button>`
      : "";

    // Category chips.
    root.getElementById("chips").innerHTML = CATEGORIES.map((c) => {
      const n = this._countFor(c);
      const on = c === this._category;
      return `<button type="button" class="chip${on ? " on" : ""}" aria-pressed="${on}" data-action="category" data-id="${c}">${esc(t.cats[c])}<span class="n">${n}</span></button>`;
    }).join("");

    const rows = this._filtered();
    const watched = data.entities.filter((e) => e.rule && e.rule.enabled).length;
    root.getElementById("count").textContent = t.count(rows.length, watched);

    // Group by device.
    const groups = new Map();
    for (const e of rows) {
      const key = e.device_id || "";
      if (!groups.has(key)) groups.set(key, { id: e.device_id, name: e.device_name, integration: e.integration, items: [] });
      groups.get(key).items.push(e);
    }
    const list = [...groups.values()].sort((a, b) => {
      if (!a.id) return 1;
      if (!b.id) return -1;
      return (a.name || "").localeCompare(b.name || "");
    });
    for (const g of list) g.items.sort((a, b) => a.name.localeCompare(b.name));

    let html = "";
    if (this._category === "excluded" && data.excluded.integrations.length) {
      html += `<div class="card"><div class="group-head"><div class="title">${esc(t.excludedIntegrations)}</div></div>` +
        data.excluded.integrations.map((d) => `<div class="row"><div class="main"><div class="name">${esc(data.integrations[d] || d)}</div><div class="id">${esc(d)}</div></div><span></span><span></span>
          <button class="link" type="button" data-action="exclude" data-target="integration" data-id="${esc(d)}" data-value="0">${esc(t.includeIntegration)}</button></div>`).join("") +
        `</div>`;
    }
    if (!list.length && !html) {
      html = `<div class="empty">${esc(t.empty)}</div>`;
    }
    const excludedView = this._category === "excluded";
    for (const g of list.slice(0, this._limit)) {
      const devExcluded = g.id && data.excluded.devices.includes(g.id);
      const intName = g.integration ? data.integrations[g.integration] || g.integration : "";
      const head = `<div class="group-head"><div class="title">${esc(g.name || t.noDevice)}<small>${esc(intName)}</small></div>` +
        (g.id && (!excludedView || devExcluded)
          ? `<button class="link" type="button" data-action="exclude" data-target="device" data-id="${esc(g.id)}" data-value="${devExcluded ? "0" : "1"}">${esc(devExcluded ? t.includeDevice : t.excludeDevice)}</button>`
          : "") + `</div>`;
      const items = g.items.map((e) => this._rowHtml(e, excludedView)).join("");
      html += `<div class="card">${head}${items}</div>`;
    }
    if (list.length > this._limit) {
      html += `<button class="more" type="button" data-action="more">${esc(t.more(list.length - this._limit))}</button>`;
    }
    root.getElementById("list").innerHTML = html;
  }

  _rowHtml(e, excludedView) {
    const t = this._t;
    const rule = e.rule;
    const on = !!(rule && rule.enabled);
    const crit = rule && rule.priority === "critical";
    const state = e.state == null ? "" : `${e.state}${e.unit ? " " + e.unit : ""}`;
    const name = e.device_name && e.short_name ? e.short_name : e.name;
    let action;
    if (excludedView) {
      action = this._data.excluded.entities.includes(e.entity_id)
        ? `<button class="link" type="button" data-action="exclude" data-target="entity" data-id="${esc(e.entity_id)}" data-value="0">${esc(t.includeEntity)}</button>`
        : "<span></span>";
    } else {
      action = `<label class="switch" title="${esc(t.watch)}"><input type="checkbox" data-action="watch" data-id="${esc(e.entity_id)}" aria-label="${esc(t.watch)}: ${esc(e.name)}"${on ? " checked" : ""}><span></span></label>`;
    }
    const hide = excludedView ? "" : `<button class="icon-btn" type="button" title="${esc(t.excludeEntity)}" aria-label="${esc(t.excludeEntity)}: ${esc(e.name)}" data-action="exclude" data-target="entity" data-id="${esc(e.entity_id)}" data-value="1">${ICONS.hide}</button>`;
    return `<div class="row">
      <div class="main" data-action="open" data-id="${esc(e.entity_id)}" role="button" tabindex="0">
        <div class="name">${esc(name)} ${crit ? `<span class="badge crit">${esc(t.critical)}</span>` : ""}</div>
        <div class="id">${esc(e.entity_id)} · ${esc(t.kinds[e.kind] || e.kind)}</div>
      </div>
      <span class="state" title="${esc(state)}">${esc(state)}</span>
      ${hide || "<span></span>"}
      ${action}
    </div>`;
  }

  _entity(entityId) {
    return this._data && this._data.entities.find((e) => e.entity_id === entityId);
  }

  async _toggleWatch(entityId, on) {
    const entity = this._entity(entityId);
    try {
      let rule;
      if (entity && entity.rule) {
        rule = { ...entity.rule, enabled: on };
      } else {
        const res = await this._ws("footman/rule/get", { entity_id: entityId });
        rule = { ...res.rule, enabled: on };
      }
      const res = await this._ws("footman/rule/save", { rule });
      if (entity) entity.rule = res.rule;
    } catch (err) {
      this._toast(`${this._t.error}: ${err.message || err}`);
    }
    this._renderList();
  }

  async _exclude(target, id, excluded) {
    try {
      const res = await this._ws("footman/exclude", { target, item: id, excluded });
      this._data.excluded = res.excluded;
      await this._load();
    } catch (err) {
      this._toast(`${this._t.error}: ${err.message || err}`);
    }
  }

  // ---------------------------------------------------------------- rule

  async _openRule(entityId) {
    try {
      const res = await this._ws("footman/rule/get", { entity_id: entityId });
      this._edit = { ...res, rule: { ...res.rule, details: [...res.rule.details], values: { ...res.rule.values } } };
      this._edit.entity = this._entity(entityId);
      this._edit.dict = Object.entries(this._edit.rule.values);
      this._view = "rule";
      this._render();
      window.scrollTo(0, 0);
    } catch (err) {
      this._toast(`${this._t.error}: ${err.message || err}`);
    }
  }

  _ruleHtml() {
    const t = this._t;
    const ed = this._edit;
    const r = ed.rule;
    const ent = ed.entity || { name: r.entity_id, entity_id: r.entity_id };
    const kindName = t.kinds[ed.kind] || ed.kind;
    const num = (field, min, max) =>
      `<input type="number" min="${min}" max="${max}" data-field="${field}" value="${esc(r[field])}" aria-label="${esc(field)}">`;
    const check = (field, extra = "") =>
      `<input type="checkbox" data-field="${field}"${r[field] ? " checked" : ""}${extra}>`;

    let when = "";
    if (ed.kind === "running") {
      when += `<label class="line">${t.finishPre} ${num("finish_seconds", 0, 3600)} ${esc(t.seconds)}</label>`;
      when += `<label class="line">${check("notify_start")} ${esc(t.startNotice)}</label>`;
    } else if (ed.kind === "opening") {
      when += `<label class="line">${esc(t.openPre)} ${num("open_minutes", 1, 1440)} ${esc(t.minutes)}</label>`;
    } else if (ed.kind === "connectivity") {
      when += `<label class="line">${esc(t.connPre)} ${num("connectivity_minutes", 0, 1440)} ${esc(t.minutes)}</label>`;
    } else if (ed.kind === "battery") {
      when += `<label class="line">${esc(t.batteryPre)} ${num("battery_threshold", 1, 99)} %</label>`;
    } else {
      when += `<p class="hint" style="color:inherit">${esc(t.everyChange[ed.kind] || t.everyChange.generic)}</p>`;
    }
    when += `<label class="line">${check("notify_unavailable")} ${esc(t.unavailablePre)} ${num("unavailable_minutes", 1, 1440)} ${esc(t.minutes)}</label>`;

    const prio = [["normal", t.prioNormal], ["critical", t.prioCritical]]
      .map(([v, l]) => `<button type="button" role="radio" aria-checked="${r.priority === v}" data-action="priority" data-id="${v}">${esc(l)}</button>`)
      .join("") + `<button type="button" role="radio" aria-checked="false" disabled title="${esc(t.soon)}">${esc(t.prioDigest)} (${esc(t.soon)})</button>`;

    const siblings = ed.siblings.length
      ? ed.siblings.map((s) => {
          const value = this._valueText(s, r.values);
          return `<label class="detail"><input type="checkbox" data-detail="${esc(s.entity_id)}"${r.details.includes(s.entity_id) ? " checked" : ""}>
            <span>${esc(s.name)}<span class="id" style="display:block;font-size:12px;color:var(--secondary-text-color);font-family:ui-monospace,monospace">${esc(s.entity_id)}</span></span>
            <span class="v" title="${esc(value)}">${esc(t.now)}: ${esc(value)}</span></label>`;
        }).join("")
      : `<p class="hint">${esc(t.noSiblings)}</p>`;

    const dictRows = ed.dict.map(([raw, label], i) => `
      <input class="text" type="text" data-dict="${i}" data-part="0" value="${esc(raw)}" aria-label="${esc(t.raw)}" placeholder="${esc(t.raw)}">
      <span aria-hidden="true">→</span>
      <input class="text" type="text" data-dict="${i}" data-part="1" value="${esc(label)}" aria-label="${esc(t.label)}" placeholder="${esc(t.label)}">
      <button class="icon-btn" type="button" data-action="dict-remove" data-id="${i}" aria-label="×">${ICONS.del}</button>`).join("");
    const known = new Set(ed.dict.map(([raw]) => raw));
    const suggestions = new Set();
    for (const s of ed.siblings) {
      if (!r.details.includes(s.entity_id)) continue;
      for (const o of s.options || []) suggestions.add(o);
      if (s.state != null && !["unknown", "unavailable", ""].includes(s.state) && isNaN(Number(s.state)) && !this._isTime(s)) suggestions.add(s.state);
    }
    const sugg = [...suggestions].filter((v) => !known.has(v)).slice(0, 24);

    return `
      <header>
        <button class="icon-btn" type="button" data-action="back" aria-label="${esc(t.back)}" style="color:inherit">${ICONS.back}</button>
        <h1>${esc(ent.name)}<span class="sub">${esc(r.entity_id)} · ${esc(kindName)}</span></h1>
        <button class="btn hide-narrow" type="button" data-action="test">${esc(t.test)}</button>
        <button class="btn primary" type="button" data-action="save">${esc(t.save)}</button>
      </header>
      <main>
        <div class="layout">
          <div class="left">
            <section class="card"><h2>${esc(t.when)}</h2><p class="hint">${esc(t.proposed(kindName))}</p>${when}</section>
            <section class="card"><h2>${esc(t.priority)}</h2><div class="seg" role="radiogroup" aria-label="${esc(t.priority)}">${prio}</div><p class="hint">${esc(t.prioHint)}</p></section>
            <section class="card"><h2>${esc(t.details)}</h2><p class="hint">${esc(t.detailsHint)}</p><div>${siblings}</div></section>
            <section class="card"><h2>${esc(t.dictionary)}<small>${esc(t.optional)}</small></h2><p class="hint">${esc(t.dictHint)}</p>
              ${dictRows ? `<div class="dict">${dictRows}</div>` : ""}
              ${sugg.length ? `<div class="sugg">${esc(t.suggestions)} ${sugg.map((v) => `<button type="button" data-action="dict-add" data-id="${esc(v)}">${esc(v)}</button>`).join("")}</div>` : ""}
              <div><button class="link" type="button" data-action="dict-add" data-id="">${esc(t.add)}</button></div>
            </section>
            <section class="card"><h2>${esc(t.who)}</h2><p class="hint">${esc(t.whoHint)}</p></section>
            <div class="actions">
              <button class="btn show-narrow" type="button" data-action="test">${esc(t.test)}</button>
              ${ed.saved ? `<button class="btn danger" type="button" data-action="delete">${esc(t.remove)}</button>` : ""}
            </div>
          </div>
          <div class="right">
            <section class="card"><h2>${esc(t.preview)}</h2><div id="preview">${this._previewHtml(ed.preview)}</div>
              <label class="line muted"><input type="checkbox" disabled> ${esc(t.ai)}</label>
              <p class="hint">${esc(t.aiSoon)}</p>
            </section>
          </div>
        </div>
      </main>`;
  }

  _isTime(s) {
    return s.device_class === "timestamp" || /^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}/.test(s.state || "");
  }

  _valueText(s, values) {
    if (s.state == null) return "";
    if (values[s.state]) return `${s.state} → ${values[s.state]}`;
    if (this._isTime(s)) {
      const d = new Date(s.state);
      if (!isNaN(d)) return d.toLocaleTimeString(this._hass.language || undefined, { hour: "2-digit", minute: "2-digit" });
    }
    return `${s.state}${s.unit ? " " + s.unit : ""}`;
  }

  _previewHtml(preview) {
    const t = this._t;
    if (!preview || !preview.length) return `<p class="hint">${esc(t.previewEmpty)}</p>`;
    return preview.map((p) => `<div class="ev">${esc(t.events[p.event] || p.event)}</div><div class="bubble">${esc(p.message)}</div>`).join("");
  }

  _ruleOut() {
    const r = { ...this._edit.rule };
    r.values = {};
    for (const [raw, label] of this._edit.dict) {
      if (raw.trim() && label.trim()) r.values[raw.trim()] = label.trim();
    }
    for (const f of ["open_minutes", "finish_seconds", "connectivity_minutes", "battery_threshold", "unavailable_minutes"]) {
      r[f] = Math.round(Number(r[f]) || 0);
    }
    r.open_minutes = Math.max(1, r.open_minutes);
    r.unavailable_minutes = Math.max(1, r.unavailable_minutes);
    r.battery_threshold = Math.min(99, Math.max(1, r.battery_threshold));
    return r;
  }

  _schedulePreview() {
    clearTimeout(this._previewTimer);
    this._previewTimer = setTimeout(async () => {
      if (this._view !== "rule") return;
      try {
        const res = await this._ws("footman/preview", { rule: this._ruleOut() });
        this._edit.preview = res.preview;
        const el = this.shadowRoot.getElementById("preview");
        if (el) el.innerHTML = this._previewHtml(res.preview);
      } catch (_err) {
        /* preview is best effort */
      }
    }, 300);
  }

  async _saveRule() {
    const t = this._t;
    try {
      const rule = { ...this._ruleOut(), enabled: true };
      const res = await this._ws("footman/rule/save", { rule });
      this._edit.saved = true;
      if (this._edit.entity) this._edit.entity.rule = res.rule;
      this._toast(t.saved);
      this._view = "list";
      this._render();
    } catch (err) {
      this._toast(`${t.error}: ${err.message || err}`);
    }
  }

  async _deleteRule() {
    try {
      await this._ws("footman/rule/delete", { entity_id: this._edit.rule.entity_id });
      if (this._edit.entity) this._edit.entity.rule = null;
      this._view = "list";
      this._render();
    } catch (err) {
      this._toast(`${this._t.error}: ${err.message || err}`);
    }
  }

  async _testRule() {
    const t = this._t;
    try {
      const res = await this._ws("footman/test_rule", { rule: this._ruleOut() });
      const delivered = res.results.delivered;
      const skipped = Object.entries(res.results.skipped).map(([c, why]) => `${c}: ${why}`).join(", ");
      this._toast(delivered.length ? `${t.sent} (${delivered.join(", ")})` : `${t.notSent}${skipped ? ` — ${skipped}` : ""}`);
    } catch (err) {
      this._toast(`${t.error}: ${err.message || err}`);
    }
  }

  // ---------------------------------------------------------------- events

  _onClick(ev) {
    const el = ev.target.closest("[data-action]");
    if (!el || el.tagName === "INPUT") return;
    const { action, id } = el.dataset;
    switch (action) {
      case "category":
        this._category = id;
        this._limit = PAGE_GROUPS;
        this._renderList();
        break;
      case "more":
        this._limit += PAGE_GROUPS;
        this._renderList();
        break;
      case "open":
        this._openRule(id);
        break;
      case "exclude":
        this._exclude(el.dataset.target, id, el.dataset.value === "1");
        break;
      case "back":
        this._view = "list";
        this._render();
        break;
      case "priority":
        this._edit.rule.priority = id;
        this.shadowRoot.querySelectorAll('[data-action="priority"]').forEach((b) => b.setAttribute("aria-checked", String(b.dataset.id === id)));
        this._schedulePreview();
        break;
      case "dict-add":
        this._edit.dict.push([id || "", ""]);
        this._rerenderRule(id ? `[data-dict="${this._edit.dict.length - 1}"][data-part="1"]` : `[data-dict="${this._edit.dict.length - 1}"][data-part="0"]`);
        break;
      case "dict-remove":
        this._edit.dict.splice(Number(id), 1);
        this._rerenderRule();
        this._schedulePreview();
        break;
      case "save":
        this._saveRule();
        break;
      case "delete":
        this._deleteRule();
        break;
      case "test":
        this._testRule();
        break;
      default:
        break;
    }
  }

  _rerenderRule(focusSelector) {
    const y = window.scrollY;
    this._render();
    window.scrollTo(0, y);
    if (focusSelector) {
      const el = this.shadowRoot.querySelector(focusSelector);
      if (el) el.focus();
    }
  }

  _onInput(ev) {
    const el = ev.target;
    if (el.id === "search") {
      this._search = el.value;
      this._limit = PAGE_GROUPS;
      this._renderList();
      return;
    }
    if (this._view !== "rule") return;
    if (el.dataset.field && el.type === "number") {
      this._edit.rule[el.dataset.field] = el.value;
      this._schedulePreview();
    } else if (el.dataset.dict !== undefined) {
      this._edit.dict[Number(el.dataset.dict)][Number(el.dataset.part)] = el.value;
      this._schedulePreview();
    }
  }

  _onChange(ev) {
    const el = ev.target;
    if (el.id === "integration") {
      this._integration = el.value;
      this._limit = PAGE_GROUPS;
      this._renderList();
      return;
    }
    if (el.dataset.action === "watch") {
      this._toggleWatch(el.dataset.id, el.checked);
      return;
    }
    if (this._view !== "rule") return;
    if (el.dataset.field && el.type === "checkbox") {
      this._edit.rule[el.dataset.field] = el.checked;
      this._schedulePreview();
    } else if (el.dataset.detail) {
      const details = this._edit.rule.details.filter((d) => d !== el.dataset.detail);
      if (el.checked) details.push(el.dataset.detail);
      this._edit.rule.details = details;
      this._rerenderRule();
      this._schedulePreview();
    }
  }
}

customElements.define("footman-panel", FootmanPanel);
