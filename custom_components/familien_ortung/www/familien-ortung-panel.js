/* Familien-Ortung – Seitenleisten-Panel: Radar, Personen, weitere Geräte, Ereignisprotokoll */
(() => {
const ICON = {
  phone: '<path d="M8 2h8a2 2 0 0 1 2 2v16a2 2 0 0 1-2 2H8a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2zm3 17h2" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"/>',
  tablet: '<rect x="4" y="2.5" width="16" height="19" rx="2.5" fill="none" stroke="currentColor" stroke-width="1.8"/><path d="M11 18.5h2" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"/>',
  watch: '<rect x="6.5" y="6" width="11" height="12" rx="3" fill="none" stroke="currentColor" stroke-width="1.8"/><path d="M9 6l.6-3.5h4.8L15 6M9 18l.6 3.5h4.8L15 18M12 9.5V12l1.6 1.2" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round"/>',
  mac: '<rect x="3" y="4" width="18" height="12" rx="2" fill="none" stroke="currentColor" stroke-width="1.8"/><path d="M1.5 19.5h21" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"/>',
  home: '<path d="M3 11l9-7 9 7v9a1 1 0 0 1-1 1h-5v-6h-6v6H4a1 1 0 0 1-1-1z" fill="currentColor"/>',
  log: '<path d="M5 4h14v16H5zM8 8h8M8 12h8M8 16h5" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"/>',
  info: '<circle cx="12" cy="12" r="9" fill="none" stroke="currentColor" stroke-width="1.8"/><path d="M12 11v6M12 7.5v.5" stroke="currentColor" stroke-width="2" stroke-linecap="round"/>',
  bolt: '<path d="M13 2L5 13h6l-1 9 8-11h-6z" fill="currentColor"/>',
  menu: '<path d="M3 6h18M3 12h18M3 18h18" stroke="currentColor" stroke-width="2" stroke-linecap="round"/>',
};
const svg = (n, s = 20) => `<svg viewBox="0 0 24 24" width="${s}" height="${s}">${ICON[n] || ""}</svg>`;
const esc = (s) => String(s ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));

const CSS = `
:host{display:block;height:100%;overflow:hidden}*{box-sizing:border-box}.grid>*,.t{min-width:0}
*{box-sizing:border-box}
.wrap{position:relative;overflow-y:auto;overflow-x:hidden;box-sizing:border-box;min-height:100%;height:100%;color:#e8eef5;padding:22px clamp(12px,2.4vw,34px) 28px;
 font-family:var(--paper-font-body1_-_font-family,Roboto,"Segoe UI",sans-serif);
 background:radial-gradient(120% 80% at 0% 0%,#2a2350 0%,#121a2e 45%,#081019 100%)}
.bgorb{position:absolute;border-radius:50%;filter:blur(90px);opacity:.26;animation:orb 26s ease-in-out infinite;pointer-events:none}
@keyframes orb{50%{transform:translate(60px,40px) scale(1.15)}}
@keyframes enter{from{opacity:0;transform:translateY(18px)}to{opacity:1;transform:none}}
.t{position:relative;border-radius:24px;padding:18px 20px;overflow:hidden;
 background:linear-gradient(160deg,rgba(255,255,255,.075),rgba(255,255,255,.02));border:1px solid rgba(255,255,255,.08);
 box-shadow:0 18px 40px rgba(0,0,0,.35),inset 0 1px 0 rgba(255,255,255,.07)}
.t::after{content:"";position:absolute;inset:0;border-radius:inherit;pointer-events:none;background:radial-gradient(70% 60% at 30% 0%,rgba(255,255,255,.07),transparent 60%)}
.lbl{font-size:13px;letter-spacing:.12em;text-transform:uppercase;color:#8aa0b6;display:flex;align-items:center;gap:10px;margin-bottom:12px}
.lbl .r{margin-left:auto;letter-spacing:.03em;text-transform:none;color:#9fb2c6}
.head{position:relative;display:flex;align-items:center;gap:18px;flex-wrap:wrap;margin-bottom:18px}
.menu{display:none;background:none;border:0;color:#dfe8f2;cursor:pointer;padding:6px}
:host([narrow]) .menu{display:block}
.head h1{margin:0;font-size:clamp(26px,3vw,38px);font-weight:600;letter-spacing:.3px}
.head .sub{color:#8aa0b6;font-size:16px;margin-top:4px}
.head .btns{margin-left:auto;display:flex;gap:10px;flex-wrap:wrap}
.btn{display:inline-flex;align-items:center;gap:8px;padding:9px 16px;border-radius:999px;font-size:15px;cursor:pointer;color:#dfe8f2;
 background:rgba(255,255,255,.06);border:1px solid rgba(255,255,255,.12);transition:background .2s}
.btn:hover,.btn.on{background:rgba(255,255,255,.14)}
.grid{position:relative;display:grid;grid-template-columns:minmax(300px,440px) minmax(0,1fr);gap:18px;align-items:start}
@media (max-width:900px){.grid{grid-template-columns:1fr}}
.radar{aspect-ratio:1;width:100%;display:block}
.radar .ring{fill:none;stroke:rgba(140,170,210,.16);stroke-width:1}
.radar .rl{fill:#6f8399;font-size:10px}
.radar .sweep{transform-origin:200px 200px;animation:sweep 6s linear infinite}
@keyframes sweep{to{transform:rotate(360deg)}}
.radar .dot{cursor:pointer;transition:transform 1.2s cubic-bezier(.3,1.3,.5,1)}
.radar .pulse{transform-box:fill-box;transform-origin:center;animation:pulse 2.4s ease-out infinite}
@keyframes pulse{from{transform:scale(.6);opacity:.8}to{transform:scale(2.6);opacity:0}}
.radar .nm{font-size:12px;font-weight:600;paint-order:stroke;stroke:#0b1222;stroke-width:3px}
.radar .homec{animation:breathe 4s ease-in-out infinite;transform-box:fill-box;transform-origin:center}
@keyframes breathe{50%{transform:scale(1.08)}}
.homelist{display:flex;flex-wrap:wrap;gap:8px;margin-top:6px;justify-content:center}
.hchip{display:inline-flex;align-items:center;gap:7px;padding:5px 12px;border-radius:999px;font-size:13px;background:rgba(255,255,255,.06);border:1px solid rgba(255,255,255,.1)}
.hchip i{width:9px;height:9px;border-radius:50%;background:var(--c);box-shadow:0 0 8px var(--c)}
.people{display:grid;grid-template-columns:repeat(auto-fill,minmax(290px,1fr));gap:14px}
.p{cursor:pointer;animation:enter .6s both;padding:16px 16px 14px;display:flex;flex-direction:column;gap:12px;
 border-top:3px solid color-mix(in srgb,var(--c) 70%,transparent)}
.p.away{background:linear-gradient(160deg,color-mix(in srgb,var(--c) 12%,rgba(255,255,255,.04)),rgba(255,255,255,.02))}
.p.stale{opacity:.62}
.ptop{display:flex;align-items:center;gap:13px}
.av{position:relative;flex:0 0 58px;width:58px;height:58px;border-radius:50%;display:grid;place-items:center;font-size:24px;font-weight:600;color:#0b1222;
 background:var(--c) center/cover no-repeat;box-shadow:0 0 0 3px #0b1222,0 0 0 5px color-mix(in srgb,var(--c) 75%,transparent),0 0 22px color-mix(in srgb,var(--c) 45%,transparent)}
.av .st{position:absolute;right:-3px;bottom:-3px;width:22px;height:22px;border-radius:50%;display:grid;place-items:center;background:#0b1222;color:var(--sc)}
.pn{min-width:0;flex:1}
.pn b{display:block;font-size:20px;font-weight:600}
.pn .w{font-size:15px;color:var(--wc,#cfe0ee);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.pn .since{font-size:13px;color:#8aa0b6;margin-top:1px}
.bat{flex:0 0 auto;position:relative;width:46px;height:46px}
.bat svg{transform:rotate(-90deg)}
.bat span{position:absolute;inset:0;display:grid;place-items:center;font-size:12px;font-weight:600}
.bat .ch{position:absolute;inset:auto;right:-4px;top:-4px;color:#ffd54a;filter:drop-shadow(0 0 4px #ffd54a)}
.kvs{display:grid;grid-template-columns:repeat(3,1fr);gap:8px}
.kv{padding:7px 9px;border-radius:12px;background:rgba(255,255,255,.04);border:1px solid rgba(255,255,255,.06);min-width:0}
.kv small{display:block;font-size:11px;letter-spacing:.06em;text-transform:uppercase;color:#7f93a8}
.kv span{display:block;font-size:14px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.trip{position:relative;height:6px;border-radius:3px;background:rgba(255,255,255,.07);overflow:hidden}
.trip i{position:absolute;inset:0 auto 0 0;border-radius:3px;background:linear-gradient(90deg,transparent,var(--c));box-shadow:0 0 10px var(--c)}
.trip.to i{animation:flow 1.6s linear infinite;background-size:40px 100%;background-image:linear-gradient(90deg,transparent 0 50%,rgba(255,255,255,.45) 50% 60%,transparent 60%),linear-gradient(90deg,transparent,var(--c))}
@keyframes flow{to{background-position:40px 0,0 0}}
.warn{font-size:13px;color:#ff8f8f}
.src{font-size:12px;color:#7f93a8}
.devs,.log{position:relative;margin-top:18px}
.drow{display:grid;grid-template-columns:repeat(auto-fill,minmax(210px,1fr));gap:12px}
.d{display:flex;align-items:center;gap:12px;padding:12px 14px;border-radius:16px;cursor:pointer;background:rgba(255,255,255,.045);border:1px solid rgba(255,255,255,.07);animation:enter .6s both}
.d .ic{position:relative;flex:0 0 54px;height:54px;border-radius:14px;display:grid;place-items:center;color:#9cc7ff;
 background:radial-gradient(circle at 50% 40%,rgba(120,190,255,.22),rgba(90,180,255,.06));overflow:hidden}
.d .ic img{position:absolute;inset:3px;width:calc(100% - 6px);height:calc(100% - 6px);object-fit:contain;filter:drop-shadow(0 3px 6px rgba(0,0,0,.45))}
.d .tx{min-width:0;flex:1}
.d b{display:block;font-size:15px;font-weight:600}
.d small{display:block;font-size:13px;color:#8aa0b6;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.d .bb{width:52px}
.d .bb div{height:7px;border-radius:4px;background:rgba(255,255,255,.08);overflow:hidden}
.d .bb i{display:block;height:100%;border-radius:4px;background:var(--bc)}
.d .bb span{display:block;text-align:right;font-size:12px;color:#9fb2c6;margin-top:3px}
.ev{display:grid;grid-template-columns:110px 14px 1fr;gap:10px;align-items:center;padding:8px 4px;border-bottom:1px solid rgba(255,255,255,.05);font-size:14px}
.ev:last-child{border:0}
.ev time{color:#8aa0b6;font-variant-numeric:tabular-nums}
.ev i{width:10px;height:10px;border-radius:50%;background:var(--c);box-shadow:0 0 8px var(--c)}
.empty{color:#8aa0b6;font-size:14px;padding:6px 2px}
.modal{position:fixed;inset:0;z-index:10;display:grid;place-items:center;background:rgba(3,8,16,.62);backdrop-filter:blur(6px);animation:enter .25s both}
.modal[hidden]{display:none}
.mbox{width:min(760px,94vw);max-height:92vh;overflow:auto;padding:18px;border-top:3px solid var(--c)}
.mhead{display:flex;align-items:center;gap:12px;margin-bottom:12px}
.mhead b{font-size:22px}
.mhead .w{color:#cfe0ee;font-size:15px}
.mhead .x{margin-left:auto;cursor:pointer;font-size:26px;line-height:1;color:#9fb2c6;padding:4px 8px}
.map{position:relative;width:100%;aspect-ratio:16/10;border-radius:18px;overflow:hidden;border:1px solid rgba(255,255,255,.1);background:#0b1222}
.map iframe{position:absolute;inset:0;width:100%;height:100%;border:0;filter:invert(.92) hue-rotate(180deg) saturate(.75) brightness(.95)}
.mrow{display:flex;gap:10px;flex-wrap:wrap;margin-top:12px}
.mrow .kv{flex:1 1 140px}
.mlinks{display:flex;gap:10px;flex-wrap:wrap;margin-top:12px}
.foot{position:relative;margin-top:14px;font-size:12px;color:#5f7389;text-align:right}
.wrap.ready .p,.wrap.ready .d{animation:none}
`;

class FamilienOrtungPanel extends HTMLElement {
  set hass(h) {
    const first = !this._hass;
    this._hass = h;
    if (!this._built) this._build();
    if (first) this._laden();
  }
  set narrow(n) { this.toggleAttribute("narrow", !!n); }
  set panel(_p) {}
  connectedCallback() {
    this._poll = setInterval(() => this._laden(), 15000);
    this._tick = setInterval(() => this._render(), 30000);
    if (this._hass) this._laden();
  }
  disconnectedCallback() { clearInterval(this._poll); clearInterval(this._tick); }

  async _laden() {
    if (!this._hass) return;
    try {
      this._d = await this._hass.callWS({ type: "familien_ortung/daten" });
      this._err = null;
    } catch (e) { this._err = e.message || String(e); }
    this._render();
  }

  _build() {
    this._built = true;
    const r = this.shadowRoot || this.attachShadow({ mode: "open" });
    r.innerHTML = `<style>${CSS}</style><div class="wrap">
      <div class="bgorb" style="width:460px;height:460px;left:-160px;top:-160px;background:#6a4cff"></div>
      <div class="bgorb" style="width:420px;height:420px;right:-140px;top:320px;background:#0fb5c9;animation-delay:-9s"></div>
      <div class="head"><button class="menu" id="menu">${svg("menu", 24)}</button>
        <div><h1>Familie unterwegs</h1><div class="sub" id="sub"></div></div>
        <div class="btns"><span class="btn" id="logbtn">${svg("log", 18)} Ereignisprotokoll</span>
        <span class="btn" data-nav="/config/integrations/integration/familien_ortung">${svg("info", 18)} Einstellungen</span></div></div>
      <div class="log t" id="logbox" hidden><div class="lbl">Ereignisprotokoll <span class="r" id="lsum"></span></div><div id="log"></div></div>
      <div class="grid">
        <div class="t"><div class="lbl">Radar <span class="r" id="rscale"></span></div>
          <svg class="radar" viewBox="0 0 400 400">
            <defs><radialGradient id="og" cx="50%" cy="50%" r="50%"><stop offset="0" stop-color="#1d2b4a"/><stop offset="1" stop-color="#0b1222" stop-opacity="0"/></radialGradient>
            <linearGradient id="sw" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#5ab4ff" stop-opacity="0"/><stop offset="1" stop-color="#5ab4ff" stop-opacity=".35"/></linearGradient></defs>
            <circle cx="200" cy="200" r="190" fill="url(#og)"/>
            <g id="rings"></g>
            <path class="sweep" d="M200 200 L390 200 A190 190 0 0 0 364.5 105 Z" fill="url(#sw)"/>
            <g id="dots"></g>
            <g class="homec"><circle cx="200" cy="200" r="17" fill="#0b1222" stroke="#8BD46A" stroke-width="2"/><g transform="translate(189 189) scale(.92)" style="color:#8BD46A">${ICON.home}</g></g>
          </svg>
          <div class="homelist" id="homelist"></div></div>
        <div class="people" id="people"></div>
      </div>
      <div class="devs t" id="devbox"><div class="lbl">Weitere Geräte <span class="r" id="dsum"></span></div><div class="drow" id="devs"></div></div>
      <div class="foot" id="foot"></div>
      <div class="modal" id="modal" hidden><div class="t mbox" id="mbox"></div></div></div>`;
    r.getElementById("menu").addEventListener("click", () =>
      this.dispatchEvent(new CustomEvent("hass-toggle-menu", { bubbles: true, composed: true })));
    r.getElementById("logbtn").addEventListener("click", (e) => {
      const box = r.getElementById("logbox");
      box.hidden = !box.hidden;
      e.currentTarget.classList.toggle("on", !box.hidden);
    });
    r.addEventListener("click", (e) => {
      const n = e.target.closest("[data-nav]");
      if (n) {
        history.pushState(null, "", n.dataset.nav);
        window.dispatchEvent(new CustomEvent("location-changed"));
        return;
      }
      if (e.target.id === "modal" || e.target.closest(".x")) { r.getElementById("modal").hidden = true; return; }
      const pk = e.target.closest("[data-person]");
      if (pk) { this._karte(+pk.dataset.person); return; }
      const m = e.target.closest("[data-ent]");
      if (m && m.dataset.ent) this.dispatchEvent(new CustomEvent("hass-more-info", { bubbles: true, composed: true, detail: { entityId: m.dataset.ent } }));
    });
  }

  _ts(s) { if (!s) return null; const d = new Date(s); return isNaN(d) ? null : d; }
  _ago(d) {
    if (!d) return "–";
    const m = Math.round((Date.now() - d) / 60000);
    if (m < 1) return "gerade eben";
    if (m < 60) return `vor ${m} min`;
    const h = Math.floor(m / 60);
    if (h < 24) return `vor ${h} Std`;
    return `vor ${Math.floor(h / 24)} T`;
  }
  _clock(d) {
    if (!d) return "";
    const t = d.toLocaleTimeString("de-DE", { hour: "2-digit", minute: "2-digit" });
    const today = new Date(); today.setHours(0, 0, 0, 0);
    const day = Math.round((today - new Date(d).setHours(0, 0, 0, 0)) / 86400000);
    return day === 0 ? t : day === 1 ? `gestern ${t}` : `${d.toLocaleDateString("de-DE", { weekday: "short" })} ${t}`;
  }
  _km(k) {
    if (k == null || isNaN(k)) return "–";
    if (k < 1) return `${Math.round(k * 1000)} m`;
    return `${(k < 10 ? k.toFixed(1) : Math.round(k)).toString().replace(".", ",")} km`;
  }
  _zoneName(z) {
    if (!z || ["home", "not_home", "unknown", "unavailable"].includes(z)) return null;
    return this._d?.zonen?.[z] || z;
  }
  _batColor(b) { return b == null ? "#6f8399" : b <= 15 ? "#ff5d5d" : b <= 35 ? "#ffb547" : "#8BD46A"; }
  _devIcon(m) { m = (m || "").toLowerCase(); return m.includes("watch") ? "watch" : m.includes("ipad") ? "tablet" : m.includes("mac") ? "mac" : "phone"; }

  _karte(i) {
    const r = this.shadowRoot, p = (this._d?.personen || [])[i];
    if (!p) return;
    const heim = this._d.heim || {};
    const lat = p.lat ?? heim.lat, lon = p.lon ?? heim.lon;
    let karte = `<div class="empty">Kein Standort bekannt.</div>`;
    if (lat != null && lon != null) {
      const km = Math.max(p.km || 0, 0.3);
      const d = Math.min(Math.max(km * 0.004, 0.004), 0.6);
      const bbox = [lon - d * 1.6, lat - d, lon + d * 1.6, lat + d].map((v) => v.toFixed(5)).join(",");
      karte = `<div class="map"><iframe loading="lazy" referrerpolicy="no-referrer"
        src="https://www.openstreetmap.org/export/embed.html?bbox=${bbox}&layer=mapnik&marker=${lat.toFixed(6)},${lon.toFixed(6)}"></iframe></div>`;
    }
    const seit = this._ts(p.seit), ank = this._ts(p.ankunft);
    const wo = p.zuhause ? "Zuhause" : (!["Unterwegs", "Steht", "Unbekannt"].includes(p.status) ? p.status : `${p.status} · ${this._km(p.km)}`);
    const kv = [["Status seit", seit ? this._clock(seit) : "–"], ["Entfernung", this._km(p.km)],
      ["Fahrtzeit", p.zuhause ? "–" : p.fahrtzeit != null ? `${p.fahrtzeit} Min` : "–"],
      ["Ankunft", ank && !p.zuhause ? `~${this._clock(ank)}` : "–"], ["Akku", p.akku != null ? `${p.akku} %` : "–"],
      ["Geortet", `${this._ago(this._ts(p.geortet))}${p.quelle ? " · " + p.quelle.replace(/ Find My$/, "") : ""}`]];
    const osm = lat != null ? `https://www.openstreetmap.org/?mlat=${lat}&mlon=${lon}#map=16/${lat}/${lon}` : null;
    const gmaps = lat != null ? `https://www.google.com/maps/search/?api=1&query=${lat},${lon}` : null;
    r.getElementById("mbox").style.setProperty("--c", p.farbe);
    r.getElementById("mbox").innerHTML = `<div class="mhead"><div class="av" style="--c:${p.farbe};${p.bild ? `background-image:url('${esc(p.bild)}')` : ""}">${p.bild ? "" : esc(p.name[0])}</div>
        <div><b>${esc(p.name)}</b><div class="w">${esc(wo)}</div></div><span class="x" title="Schließen">×</span></div>
      ${karte}
      <div class="mrow">${kv.map(([k, v]) => `<div class="kv"><small>${k}</small><span>${esc(v)}</span></div>`).join("")}</div>
      <div class="mlinks">${gmaps ? `<a class="btn" href="${gmaps}" target="_blank" rel="noopener">In Google Maps öffnen</a>` : ""}
        ${osm ? `<a class="btn" href="${osm}" target="_blank" rel="noopener">OpenStreetMap</a>` : ""}
        <span class="btn" data-ent="${esc(p.tracker)}">Verlauf &amp; Details</span></div>`;
    r.getElementById("modal").hidden = false;
  }

  _render() {
    if (!this._built) return;
    const r = this.shadowRoot;
    if (this._err && !this._d) { r.getElementById("sub").textContent = `Fehler: ${this._err}`; return; }
    if (!this._d) { r.getElementById("sub").textContent = "Lade …"; return; }
    const { heim, personen, geraete } = this._d;

    const ppl = personen.map((p, i) => {
      const geortet = this._ts(p.geortet);
      const zone = !p.zuhause && !["Unterwegs", "Steht", "Unbekannt"].includes(p.status) ? p.status : null;
      return { ...p, i, geortet, zone, stale: geortet ? Date.now() - geortet > 3 * 3600e3 : true };
    });
    const atHome = ppl.filter((p) => p.zuhause), away = ppl.filter((p) => !p.zuhause);
    r.getElementById("sub").textContent = ppl.length
      ? `${atHome.length} von ${ppl.length} zuhause` + (away.length ? ` · unterwegs: ${away.map((p) => p.name).join(", ")}` : "")
      : "Noch keine Person eingerichtet – unter Einstellungen „Dienst hinzufügen“.";

    /* Radar: logarithmischer Abstand, Richtung aus Koordinaten */
    const maxD = Math.max(2, ...away.map((p) => p.km || 0));
    const R = 172, r0 = 30;
    const scale = (k) => r0 + (R - r0) * Math.log10(1 + k * 4) / Math.log10(1 + maxD * 4);
    r.getElementById("rings").innerHTML = [0.5, 2, 10, 50, 200].filter((k) => k < maxD * 1.05).map((k) => {
      const rr = scale(k);
      return `<circle class="ring" cx="200" cy="200" r="${rr.toFixed(1)}"/><text class="rl" x="${(200 + rr * 0.71 + 3).toFixed(1)}" y="${(200 - rr * 0.71 - 3).toFixed(1)}">${this._km(k)}</text>`;
    }).join("") + `<circle class="ring" cx="200" cy="200" r="${R}" style="stroke:rgba(140,170,210,.28)"/>`;
    r.getElementById("rscale").textContent = `bis ${this._km(maxD)}`;
    r.getElementById("dots").innerHTML = away.map((p) => {
      let ang = (p.i / ppl.length) * Math.PI * 2;
      if (heim.lat != null && p.lat != null) {
        const dx = (p.lon - heim.lon) * Math.cos((heim.lat * Math.PI) / 180), dy = p.lat - heim.lat;
        if (dx || dy) ang = Math.atan2(-dy, dx);
      }
      const rr = scale(p.km || 0), x = 200 + rr * Math.cos(ang), y = 200 + rr * Math.sin(ang);
      const lx = x > 300 ? -10 : 10, anchor = x > 300 ? "end" : "start";
      return `<g class="dot" data-person="${p.i}" style="transform:translate(${x.toFixed(1)}px,${y.toFixed(1)}px);opacity:${p.stale ? 0.5 : 1}">
        <circle class="pulse" r="9" fill="${p.farbe}" opacity=".5"/><circle r="7" fill="${p.farbe}" stroke="#0b1222" stroke-width="2"/>
        <text class="nm" x="${lx}" y="4" text-anchor="${anchor}" fill="${p.farbe}">${esc(p.name)}</text></g>`;
    }).join("");
    r.getElementById("homelist").innerHTML = atHome.length
      ? atHome.map((p) => `<span class="hchip" style="--c:${p.farbe}"><i></i>${esc(p.name)}</span>`).join("")
      : `<span class="hchip" style="--c:#6f8399"><i></i>niemand zuhause</span>`;

    /* Personen */
    r.getElementById("people").innerHTML = ppl.map((p, n) => {
      const seit = this._ts(p.seit), ank = this._ts(p.ankunft);
      let where, wc = "#cfe0ee";
      if (p.zuhause) { where = "Zuhause"; wc = "#8BD46A"; }
      else if (p.zone) { where = p.zone; wc = "#ffd27a"; }
      else { where = `${p.status || "Unterwegs"} · ${this._km(p.km)}`; }
      const towards = p.richtung === "Kommt näher";
      const dirTxt = !p.zuhause && !p.zone && p.richtung && p.richtung !== "Unverändert" ? p.richtung.toLowerCase() : "";
      const sinceTxt = [dirTxt, seit ? `${p.zuhause ? "da seit" : p.zone ? "dort seit" : "weg seit"} ${this._clock(seit)}` : ""].filter(Boolean).join(" · ");
      const b = p.akku, bc = this._batColor(b), C = 2 * Math.PI * 19;
      const moving = !p.zuhause && p.fahrtzeit > 0;
      const kvs = p.zuhause
        ? [["Erkannt", (p.quellen || []).join(", ") || "GPS"], ["Geortet", this._ago(p.geortet)], ["Akku", b != null ? `${b} %` : "–"]]
        : !moving ? [["Entfernung", this._km(p.km)], ["Geortet", this._ago(p.geortet)], ["Akku", b != null ? `${b} %` : "–"]]
        : [["Entfernung", this._km(p.km)], [towards && ank ? "Ankunft" : "Fahrzeit", towards && ank ? `~${this._clock(ank)}` : `${Math.round(p.fahrtzeit)} Min`], ["Geortet", this._ago(p.geortet)]];
      const trip = moving ? `<div class="trip ${towards ? "to" : ""}"><i style="width:${Math.max(6, Math.min(100, 100 - (scale(p.km || 0) - r0) / (R - r0) * 100)).toFixed(0)}%"></i></div>` : "";
      const warn = ["unavailable", "unknown"].includes(p.quelle_zustand) ? `<div class="warn">⚠ Standortquelle nicht erreichbar</div>`
        : p.stale ? `<div class="warn">Letzte Ortung ${this._ago(p.geortet)}</div>` : "";
      return `<div class="t p ${p.zuhause ? "" : "away"} ${p.stale ? "stale" : ""}" style="--c:${p.farbe};animation-delay:${n * 0.06}s" data-person="${p.i}">
        <div class="ptop">
          <div class="av" style="${p.bild ? `background-image:url('${esc(p.bild)}')` : ""};--sc:${p.zuhause ? "#8BD46A" : "#5ab4ff"}">${p.bild ? "" : esc(p.name[0])}
            <span class="st">${p.zuhause ? svg("home", 13) : svg("phone", 13)}</span></div>
          <div class="pn"><b>${esc(p.name)}</b><div class="w" style="--wc:${wc}">${esc(where)}</div><div class="since">${esc(sinceTxt)}</div></div>
          <div class="bat" title="Akku"><svg viewBox="0 0 46 46" width="46" height="46"><circle cx="23" cy="23" r="19" fill="none" stroke="rgba(255,255,255,.09)" stroke-width="4"/>
            <circle cx="23" cy="23" r="19" fill="none" stroke="${bc}" stroke-width="4" stroke-linecap="round" stroke-dasharray="${((b ?? 0) / 100 * C).toFixed(1)} ${C.toFixed(1)}" style="filter:drop-shadow(0 0 4px ${bc})"/></svg>
            <span>${b ?? "–"}</span>${p.laedt ? `<span class="ch">${svg("bolt", 14)}</span>` : ""}</div>
        </div>
        ${trip}
        <div class="kvs">${kvs.map(([k, v]) => `<div class="kv"><small>${k}</small><span>${esc(v)}</span></div>`).join("")}</div>
        ${warn}${p.quelle ? `<div class="src">geortet über ${esc(p.quelle.replace(/ Find My$/, ""))}</div>` : ""}
      </div>`;
    }).join("");

    /* Weitere Geräte */
    const box = r.getElementById("devbox");
    box.hidden = !geraete.length;
    const low = geraete.filter((g) => g.akku != null && g.akku <= 20).length;
    r.getElementById("dsum").textContent = low ? `${low} mit schwachem Akku` : `${geraete.length} Geräte`;
    r.getElementById("devs").innerHTML = geraete.map((g, n) => {
      const zn = g.zustand === "home" ? "Zuhause" : this._zoneName(g.zustand);
      const geortet = this._ts(g.geortet), stale = geortet ? Date.now() - geortet > 6 * 3600e3 : true;
      const where = zn || (g.km != null ? `Unterwegs · ${this._km(g.km)}` : "kein Standort");
      return `<div class="d" data-ent="${esc(g.tracker)}" style="animation-delay:${0.3 + n * 0.05}s;${stale ? "opacity:.6" : ""}">
        <div class="ic">${svg(this._devIcon(g.modell), 26)}${(g.bilder || []).length ? `<img alt="" src="${esc(g.bilder[0])}" data-alt="${esc((g.bilder || []).slice(1).join("|"))}">` : ""}</div>
        <div class="tx"><b>${esc(g.name)}</b><small>${esc(where)} · ${this._ago(geortet)}</small></div>
        <div class="bb" style="--bc:${this._batColor(g.akku)}"><div><i style="width:${g.akku ?? 0}%"></i></div><span>${g.laedt ? "⚡ " : ""}${g.akku ?? "–"} %</span></div></div>`;
    }).join("");
    r.getElementById("devs").querySelectorAll("img").forEach((img) => {
      img.onerror = () => { const rest = (img.dataset.alt || "").split("|").filter(Boolean);
        if (rest.length) { img.dataset.alt = rest.slice(1).join("|"); img.src = rest[0]; } else img.remove(); };
    });

    /* Ereignisprotokoll: alle Personen, neueste zuerst */
    const parse = (z) => { const m = /^(\d\d)\.(\d\d)\. (\d\d):(\d\d)$/.exec(z || ""); if (!m) return 0;
      const d = new Date(); let t = new Date(d.getFullYear(), m[2] - 1, m[1], m[3], m[4]); if (t > d) t.setFullYear(d.getFullYear() - 1); return +t; };
    const evs = ppl.flatMap((p) => (p.ereignisse || []).map((e) => ({ ...e, c: p.farbe, t: parse(e.zeit) }))).sort((a, b) => b.t - a.t).slice(0, 60);
    r.getElementById("lsum").textContent = `${evs.length} Einträge`;
    r.getElementById("log").innerHTML = evs.length
      ? evs.map((e) => `<div class="ev" style="--c:${e.c}"><time>${esc(e.zeit)}</time><i></i><span>${esc(e.text)}</span></div>`).join("")
      : `<div class="empty">Noch keine Ereignisse. Sie entstehen, sobald jemand das Haus verlässt oder ankommt.</div>`;

    r.getElementById("foot").textContent = `Familien-Ortung · aktualisiert ${new Date().toLocaleTimeString("de-DE", { hour: "2-digit", minute: "2-digit" })}${this._err ? " · Verbindung gestört" : ""}`;
    if (!this._readyT) this._readyT = setTimeout(() => r.querySelector(".wrap").classList.add("ready"), 1500);
  }
}
if (!customElements.get("familien-ortung-panel")) customElements.define("familien-ortung-panel", FamilienOrtungPanel);
})();
