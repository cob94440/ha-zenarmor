class ZenarmorCard extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    this._config = {};
  }

  setConfig(config) {
    this._config = config || {};
    this._render();
  }

  set hass(hass) {
    this._hass = hass;
    this._render();
  }

  getCardSize() {
    return 6;
  }

  static getStubConfig() {
    return {};
  }

  _findEntity() {
    if (!this._hass) return null;
    if (this._config.entity && this._hass.states[this._config.entity]) {
      return this._hass.states[this._config.entity];
    }
    const keys = Object.keys(this._hass.states);
    const match = keys.find(
      (k) =>
        k.startsWith("sensor.") &&
        k.includes("zenarmor") &&
        this._hass.states[k].attributes &&
        "top_threats" in this._hass.states[k].attributes
    );
    return match ? this._hass.states[match] : null;
  }

  _formatBytes(bytes) {
    const val = Number(bytes) || 0;
    if (val >= 1073741824) return `${(val / 1073741824).toFixed(2)} Go`;
    if (val >= 1048576) return `${(val / 1048576).toFixed(1)} Mo`;
    if (val >= 1024) return `${(val / 1024).toFixed(0)} Ko`;
    return `${val} o`;
  }

  _formatRate(bps) {
    const val = (Number(bps) || 0) * 8;
    if (val >= 1000000) return `${(val / 1000000).toFixed(1)} Mb/s`;
    if (val >= 1000) return `${(val / 1000).toFixed(0)} kb/s`;
    return `${val} b/s`;
  }

  _escapeHtml(str) {
    return String(str ?? "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  _renderBars(items, colorVar, isBytes) {
    if (!items || items.length === 0) {
      return `<div class="empty">Aucune donnée</div>`;
    }
    const max = Math.max(...items.map((i) => Number(i.value) || 0), 1);
    return items
      .slice(0, 5)
      .map((item) => {
        const num = Number(item.value) || 0;
        const pct = Math.max(4, Math.round((num / max) * 100));
        const label = isBytes ? this._formatBytes(num) : num.toLocaleString("fr-FR");
        return `
          <div class="bar-row">
            <div class="bar-meta">
              <span class="bar-name" title="${this._escapeHtml(item.name)}">${this._escapeHtml(item.name)}</span>
              <span class="bar-val">${this._escapeHtml(label)}</span>
            </div>
            <div class="bar-track">
              <div class="bar-fill" style="width:${pct}%;background:${colorVar};"></div>
            </div>
          </div>
        `;
      })
      .join("");
  }

  _render() {
    const entity = this._findEntity();
    if (!entity) {
      this.shadowRoot.innerHTML = `
        <ha-card>
          <div style="padding:16px;color:var(--secondary-text-color);">
            Capteur Zenarmor introuvable. Vérifiez que l'intégration <b>Zenarmor (OPNsense)</b> est configurée.
          </div>
        </ha-card>
      `;
      return;
    }

    const a = entity.attributes || {};
    const title = this._config.title || "Zenarmor";
    const engineOk = Boolean(a.engine_running);
    const dbOk = Boolean(a.db_running);
    const ctiOk = Boolean(a.cti_healthy);

    const detected = Number(a.threats_detected ?? entity.state ?? 0);
    const blocked = Number(a.threats_blocked ?? 0);
    const devices = Number(a.active_devices ?? 0);
    const queries = Number(a.cti_queries ?? 0);
    const ctiRtt = a.cti_rtt ?? "-";
    const ctiRate = a.cti_success_rate ?? "-";

    this.shadowRoot.innerHTML = `
      <style>
        :host {
          display: block;
        }
        ha-card {
          padding: 16px 18px;
          color: var(--primary-text-color);
        }
        .header {
          display: flex;
          flex-wrap: wrap;
          align-items: center;
          justify-content: space-between;
          gap: 10px;
          margin-bottom: 14px;
        }
        .title-wrap {
          display: flex;
          align-items: center;
          gap: 10px;
        }
        .icon-box {
          width: 38px;
          height: 38px;
          border-radius: 10px;
          background: rgba(var(--rgb-primary-color, 3, 169, 244), 0.14);
          color: var(--primary-color);
          display: flex;
          align-items: center;
          justify-content: center;
        }
        .title {
          font-size: 16px;
          font-weight: 600;
          line-height: 1.2;
        }
        .subtitle {
          font-size: 12px;
          color: var(--secondary-text-color);
          margin-top: 2px;
        }
        .pills {
          display: flex;
          flex-wrap: wrap;
          gap: 6px;
        }
        .pill {
          font-size: 11px;
          font-weight: 600;
          padding: 3px 9px;
          border-radius: 999px;
          display: inline-flex;
          align-items: center;
          gap: 5px;
        }
        .pill.ok {
          background: rgba(76, 175, 80, 0.15);
          color: #4caf50;
        }
        .pill.err {
          background: rgba(244, 67, 54, 0.15);
          color: #f44336;
        }
        .dot {
          width: 7px;
          height: 7px;
          border-radius: 50%;
          background: currentColor;
        }
        .kpis {
          display: grid;
          grid-template-columns: repeat(4, minmax(0, 1fr));
          gap: 10px;
          margin-bottom: 16px;
        }
        @media (max-width: 640px) {
          .kpis {
            grid-template-columns: repeat(2, minmax(0, 1fr));
          }
        }
        .kpi {
          background: var(--secondary-background-color, rgba(127, 127, 127, 0.08));
          border-radius: 10px;
          padding: 10px 12px;
        }
        .kpi-label {
          font-size: 11px;
          color: var(--secondary-text-color);
          margin-bottom: 4px;
        }
        .kpi-val {
          font-size: 20px;
          font-weight: 700;
          line-height: 1.1;
        }
        .kpi-val.warn { color: #ff9800; }
        .kpi-val.danger { color: #ef5350; }
        .kpi-val.info { color: var(--primary-color); }
        .kpi-sub {
          font-size: 11px;
          color: var(--secondary-text-color);
          margin-top: 3px;
        }
        .columns {
          display: grid;
          grid-template-columns: repeat(3, minmax(0, 1fr));
          gap: 16px;
        }
        @media (max-width: 800px) {
          .columns {
            grid-template-columns: 1fr;
          }
        }
        .col-title {
          font-size: 11px;
          font-weight: 700;
          text-transform: uppercase;
          letter-spacing: 0.05em;
          color: var(--secondary-text-color);
          margin-bottom: 8px;
        }
        .bar-row {
          margin-bottom: 8px;
        }
        .bar-meta {
          display: flex;
          justify-content: space-between;
          gap: 8px;
          font-size: 12px;
          margin-bottom: 3px;
        }
        .bar-name {
          overflow: hidden;
          text-overflow: ellipsis;
          white-space: nowrap;
        }
        .bar-val {
          font-weight: 600;
          flex-shrink: 0;
          color: var(--secondary-text-color);
        }
        .bar-track {
          height: 6px;
          border-radius: 4px;
          background: var(--divider-color, rgba(127, 127, 127, 0.2));
          overflow: hidden;
        }
        .bar-fill {
          height: 100%;
          border-radius: 4px;
          transition: width 0.3s ease;
        }
        .empty {
          font-size: 12px;
          color: var(--secondary-text-color);
          font-style: italic;
        }
        .footer {
          margin-top: 14px;
          padding-top: 10px;
          border-top: 1px solid var(--divider-color, rgba(127, 127, 127, 0.2));
          display: flex;
          flex-wrap: wrap;
          justify-content: space-between;
          gap: 8px;
          font-size: 12px;
          color: var(--secondary-text-color);
        }
        .footer b {
          color: var(--primary-text-color);
        }
      </style>
      <ha-card>
        <div class="header">
          <div class="title-wrap">
            <div class="icon-box">
              <ha-icon icon="mdi:shield-check"></ha-icon>
            </div>
            <div>
              <div class="title">${this._escapeHtml(title)}</div>
              <div class="subtitle">
                v${this._escapeHtml(a.engine_version || "?")} • ${this._escapeHtml(a.hostname || "OPNsense")} • ${this._escapeHtml(a.interface_name || "lan")}
              </div>
            </div>
          </div>
          <div class="pills">
            <span class="pill ${engineOk ? "ok" : "err"}"><span class="dot"></span>Moteur ${engineOk ? "Actif" : "Arrêté"}</span>
            <span class="pill ${dbOk ? "ok" : "err"}"><span class="dot"></span>${this._escapeHtml(a.db_name || "SQLite")} ${dbOk ? "OK" : "HS"}</span>
            <span class="pill ${ctiOk ? "ok" : "err"}"><span class="dot"></span>CTI ${this._escapeHtml(ctiRtt)} ms</span>
          </div>
        </div>

        <div class="kpis">
          <div class="kpi">
            <div class="kpi-label">Menaces détectées</div>
            <div class="kpi-val ${detected > 0 ? "warn" : ""}">${detected.toLocaleString("fr-FR")}</div>
            <div class="kpi-sub">Aujourd'hui</div>
          </div>
          <div class="kpi">
            <div class="kpi-label">Menaces bloquées</div>
            <div class="kpi-val ${blocked > 0 ? "danger" : ""}">${blocked.toLocaleString("fr-FR")}</div>
            <div class="kpi-sub">Blocage actif L7</div>
          </div>
          <div class="kpi">
            <div class="kpi-label">Appareils actifs</div>
            <div class="kpi-val info">${devices.toLocaleString("fr-FR")}</div>
            <div class="kpi-sub">Sur ${this._escapeHtml(a.interface_name || "LAN")}</div>
          </div>
          <div class="kpi">
            <div class="kpi-label">Requêtes CTI</div>
            <div class="kpi-val">${queries.toLocaleString("fr-FR")}</div>
            <div class="kpi-sub">Succès ${this._escapeHtml(ctiRate)} %</div>
          </div>
        </div>

        <div class="columns">
          <div>
            <div class="col-title">Top Menaces</div>
            ${this._renderBars(a.top_threats, "#ef5350", false)}
          </div>
          <div>
            <div class="col-title">Top Applications</div>
            ${this._renderBars(a.top_apps, "#42a5f5", true)}
          </div>
          <div>
            <div class="col-title">Top Appareils</div>
            ${this._renderBars(a.top_hosts, "#26a69a", true)}
          </div>
        </div>

        <div class="footer">
          <div>
            Trafic <b>${this._escapeHtml(a.interface_name || "lan")}</b> :
            ↓ <b>${this._formatRate(a.tput_in)}</b> (${this._formatBytes(a.bytes_in)}) •
            ↑ <b>${this._formatRate(a.tput_out)}</b> (${this._formatBytes(a.bytes_out)})
          </div>
          <div>
            CPU <b>${this._escapeHtml(a.cpu_usage ?? "-")}%</b> •
            RAM <b>${this._escapeHtml(a.memory_pct ?? "-")}%</b> •
            Disque <b>${this._escapeHtml(a.disk_pct ?? "-")}%</b>
          </div>
        </div>
      </ha-card>
    `;
  }
}

if (!customElements.get("zenarmor-card")) {
  customElements.define("zenarmor-card", ZenarmorCard);
}

window.customCards = window.customCards || [];
if (!window.customCards.some((c) => c.type === "zenarmor-card")) {
  window.customCards.push({
    type: "zenarmor-card",
    name: "Zenarmor Card",
    description: "Dashboard card for Zenarmor (OPNsense) threats, apps, hosts, and CTI status.",
  });
}
