"use strict";
/* =====================================================================
   SINCRONIZACIÓN ENTRE DISPOSITIVOS (Supabase)
   ---------------------------------------------------------------------
   El progreso sigue guardándose primero en este navegador (localStorage);
   si inicias sesión con tu correo, además se guarda una copia en tu
   proyecto de Supabase y se combina con la de tus otros dispositivos.

   Sin dependencias: habla directamente con la API REST de Supabase
   (Auth = GoTrue, datos = PostgREST). La tabla y sus permisos se crean
   con scripts/supabase_setup.sql.

   Fusión de 3 vías: se guarda la última versión sincronizada («base»).
   Lo que solo cambió en un lado se toma tal cual, incluidas las cosas
   desmarcadas o borradas; si cambió en los dos (por ejemplo, estudiaste
   sin conexión en ambos), se combina sin perder avance.
   ===================================================================== */

/* Project URL y clave publishable (o anon public) del proyecto de Supabase.
   Ambas son públicas por diseño: la seguridad la dan el inicio de sesión
   y las políticas RLS de la tabla. NUNCA pongas aquí la clave secret/service_role. */
const SYNC_CFG = { url: "https://agyithqjposoeuwhdafr.supabase.co", key: "sb_publishable_GsW3wK_wJRL4Y9yPMZzFjA_nizfxwsO" };
const SYNC_TABLE = "progreso";
const SYNC_SESSION_KEY = "academia_sync_sesion";
const SYNC_BASE_KEY = "academia_sync_base";
const SYNC_PEND_KEY = "academia_sync_pendiente";

/* ---------- Fusión (funciones puras: se prueban sin navegador) ---------- */
/* JSON con claves ordenadas: dos estados con el mismo contenido dan el mismo texto. */
function canon(x){
  if (Array.isArray(x)) return "[" + x.map(canon).join(",") + "]";
  if (x && typeof x === "object") return "{" + Object.keys(x).sort().filter(k=>x[k]!==undefined).map(k=>JSON.stringify(k)+":"+canon(x[k])).join(",") + "}";
  return JSON.stringify(x === undefined ? null : x);
}
const same = (a, b) => canon(a) === canon(b);
/* Lo que se sincroniza: todo menos las preferencias propias de cada equipo (tema y Pomodoro). */
function syncable(st){ const o = Object.assign({}, st); delete o.theme; delete o.pomo; return o; }

/* Valor de 3 vías: si solo cambió un lado, gana ese lado; si cambiaron los dos, decide `conflict`. */
function pick3(b, l, r, conflict){
  if (same(l, r)) return l;
  if (same(l, b)) return r;
  if (same(r, b)) return l;
  return conflict(b, l, r);
}
function mergeMap(b, l, r, conflict){
  b = b || {}; l = l || {}; r = r || {};
  const out = {};
  for (const k of new Set([...Object.keys(l), ...Object.keys(r)])){
    const v = pick3(b[k], l[k], r[k], (bv, lv, rv) => conflict(bv, lv, rv, k));
    if (v !== undefined) out[k] = v;
  }
  return out;
}
/* Conjuntos (días, secciones leídas, checklist): se conserva lo añadido en cualquier lado
   y se quita lo que un lado quitó y el otro no volvió a añadir. */
function set3(b, l, r){
  l = l || []; r = r || [];
  if (!b) return [...new Set([...l, ...r])];
  const B = new Set(b), L = new Set(l), R = new Set(r);
  return [...new Set([...l, ...r])].filter(x => (L.has(x) && R.has(x)) || (L.has(x) && !B.has(x)) || (R.has(x) && !B.has(x)));
}
/* Contadores (minutos, aciertos, intentos): se suman los avances de ambos lados. */
function counter3(b, l, r){
  l = l || 0; r = r || 0;
  if (b == null) return Math.max(l, r);
  return Math.max(l, r, l + r - b);
}
/* Texto del cuaderno: si ambos lados solo añadieron al final, se unen los añadidos;
   si no, se conserva todo y se marca la parte que vino del otro dispositivo. */
function text3(b, l, r){
  if (!l) return r; if (!r) return l;
  if (l.includes(r)) return l; if (r.includes(l)) return r;
  if (b && l.startsWith(b) && r.startsWith(b)) return b + l.slice(b.length) + r.slice(b.length);
  return l + "\n\n---\n\n> ⚠ Texto de otro dispositivo, unido por la sincronización. Revisa y borra lo que sobre.\n\n" + r;
}

function mergeStates(base, local, remote){
  const b = base || {}, l = local, r = remote, noBase = !base;
  const out = {version: 1};
  out.modules = mergeMap(b.modules, l.modules, r.modules, (bv, lv, rv) => Math.max(lv || 0, rv || 0) || undefined);
  out.projects = mergeMap(b.projects, l.projects, r.projects, (bv, lv, rv) => {
    const E = {status: 0, repo: "", checks: []}, B = bv || (noBase ? null : E), L = lv || E, R = rv || E;
    return {status: Math.max(L.status, R.status),
      repo: pick3(B ? B.repo : undefined, L.repo, R.repo, (x, y, z) => y || z),
      checks: set3(B ? B.checks : null, L.checks, R.checks)};
  });
  out.quiz = mergeMap(b.quiz, l.quiz, r.quiz, (bv, lv, rv) => {
    if (!lv || !rv) return lv || rv;
    return {best: Math.max(lv.best, rv.best), last: lv.last, attempts: counter3(bv ? bv.attempts : null, lv.attempts, rv.attempts)};
  });
  out.notes = mergeMap(b.notes, l.notes, r.notes, (bv, lv, rv) => text3(bv, lv, rv));
  out.days = set3(base ? b.days || [] : null, l.days, r.days).sort();
  out.reads = mergeMap(b.reads, l.reads, r.reads, (bv, lv, rv) => {
    const v = set3(bv || (noBase ? null : []), lv, rv); return v.length ? v : undefined;
  });
  out.last = pick3(b.last, l.last, r.last, (bv, lv) => lv);
  out.srs = mergeMap(b.srs, l.srs, r.srs, (bv, lv, rv) => {
    if (!lv || !rv) return lv || rv;
    const nl = lv.ok + lv.ko, nr = rv.ok + rv.ko;
    return nl !== nr ? (nl > nr ? lv : rv) : (lv.due >= rv.due ? lv : rv);
  });
  out.sessions = mergeMap(b.sessions, l.sessions, r.sessions, (bv, lv, rv) => {
    const B = bv || (noBase ? null : {p: 0, t: 0}), L = lv || {p: 0, t: 0}, R = rv || {p: 0, t: 0};
    return {p: Math.min(1440, counter3(B && B.p, L.p, R.p)), t: Math.min(1440, counter3(B && B.t, L.t, R.t))};
  });
  return out;
}

/* ---------- Estado de la sincronización ---------- */
const SYNC = {state: "idle", msg: "", lastOk: 0, timer: null, running: null, again: false, applying: false,
  cardEl: null, loginMsg: "", busy: false, refreshing: null};
const syncConfigured = () => /^https:\/\/[^\s/]+$/.test(SYNC_CFG.url) && SYNC_CFG.key.length >= 20;

function readJSON(k){ try{ return JSON.parse(localStorage.getItem(k) || "null"); }catch(_){ return null; } }
function writeJSON(k, v){ try{ if (v == null) localStorage.removeItem(k); else localStorage.setItem(k, JSON.stringify(v)); }catch(_){} }
function readSession(){
  const s = readJSON(SYNC_SESSION_KEY);
  return s && typeof s.access_token === "string" && typeof s.refresh_token === "string" && s.user && typeof s.user.id === "string" ? s : null;
}
function readBase(uid){ const b = readJSON(SYNC_BASE_KEY); return b && b.uid === uid && b.data && typeof b.data === "object" ? b.data : null; }
function writeBase(uid, data){ writeJSON(SYNC_BASE_KEY, {uid, data}); }
function readPending(){ const p = readJSON(SYNC_PEND_KEY); return p && typeof p.email === "string" && Date.now() - p.at < 36e5 ? p.email : ""; }

/* ---------- Cliente REST mínimo ---------- */
const SYNC_ERRORS = {
  over_email_send_rate_limit: "Ya se enviaron varios códigos. Espera unos minutos y vuelve a intentarlo.",
  over_request_rate_limit: "Demasiados intentos seguidos. Espera un momento.",
  otp_expired: "El código es incorrecto o ya venció. Pide uno nuevo.",
  email_address_not_authorized: "Supabase solo envía correos a los miembros del proyecto: usa el mismo correo de tu cuenta de Supabase.",
  email_address_invalid: "Ese correo no es válido.",
  validation_failed: "Revisa el correo o el código."
};
async function sbFetch(path, {method = "GET", body, auth = true, headers = {}} = {}){
  const hd = Object.assign({apikey: SYNC_CFG.key, "Content-Type": "application/json"}, headers);
  if (auth){
    const s = await validSession();
    if (!s){ const e = new Error("Inicia sesión para sincronizar."); e.auth = true; throw e; }
    hd.Authorization = "Bearer " + s.access_token;
  }
  let res;
  try{ res = await fetch(SYNC_CFG.url + path, {method, headers: hd, body: body === undefined ? undefined : JSON.stringify(body), cache: "no-store"}); }
  catch(e){ const er = new Error("Sin conexión con el servidor de sincronización."); er.network = true; throw er; }
  const text = await res.text(); let data = null;
  try{ data = text ? JSON.parse(text) : null; }catch(_){}
  if (!res.ok){
    const code = data && (data.error_code || data.code);
    const raw = data && (data.msg || data.message || data.error_description || data.error);
    const e = new Error(SYNC_ERRORS[code] || (res.status === 429 ? SYNC_ERRORS.over_request_rate_limit : raw ? String(raw) : "Error " + res.status));
    e.status = res.status; e.code = code; throw e;
  }
  return data;
}
function storeSession(d, user){
  const u = user || d.user;
  const s = {access_token: d.access_token, refresh_token: d.refresh_token,
    expires_at: Number(d.expires_at) || Math.floor(Date.now() / 1000) + (Number(d.expires_in) || 3600),
    user: {id: u.id, email: u.email || ""}};
  writeJSON(SYNC_SESSION_KEY, s); return s;
}
async function validSession(){
  let s = readSession(); if (!s) return null;
  if (s.expires_at - 60 > Date.now() / 1000) return s;
  if (!SYNC.refreshing) SYNC.refreshing = (async () => {
    try{
      const d = await sbFetch("/auth/v1/token?grant_type=refresh_token", {method: "POST", auth: false, body: {refresh_token: s.refresh_token}});
      return storeSession(d);
    }catch(e){
      if (e.network) throw e;
      const now = readSession();                       // otra pestaña pudo renovarla ya
      if (now && now.expires_at - 60 > Date.now() / 1000) return now;
      signOutLocal("Tu sesión venció. Vuelve a entrar con tu correo.");
      return null;
    }finally{ SYNC.refreshing = null; }
  })();
  return SYNC.refreshing;
}
function signOutLocal(msg){
  writeJSON(SYNC_SESSION_KEY, null); writeJSON(SYNC_BASE_KEY, null);
  clearTimeout(SYNC.timer); SYNC.state = "idle"; SYNC.loginMsg = msg || "";
  drawSyncCard(); if (typeof updateChrome === "function") updateChrome();
}

/* ---------- Ciclo de sincronización ---------- */
function editing(){
  const a = document.activeElement, v = document.getElementById("view");
  return !!(a && v && v.contains(a) && (a.tagName === "TEXTAREA" || (a.tagName === "INPUT" && !["checkbox", "radio", "button", "submit", "range"].includes(a.type))));
}
function applyMerged(merged){
  SYNC.applying = true;
  try{ S = sanitize(Object.assign({}, merged, {version: 1, theme: S.theme, pomo: S.pomo})); save(); }
  finally{ SYNC.applying = false; }
  const view = currentView(), y = window.scrollY || 0;
  if ((view === "quizzes" && UI.quiz) || (view === "lecciones" && y > 80)){ toast("☁ Progreso actualizado desde otro dispositivo"); return; }
  route(); requestAnimationFrame(() => window.scrollTo(0, y));
  toast("☁ Progreso actualizado desde otro dispositivo");
}
async function syncCycle(){
  if (!syncConfigured()) return;
  if (navigator.onLine === false){ setSyncState("offline"); return; }
  const s = await validSession(); if (!s){ setSyncState("idle"); return; }
  document.dispatchEvent(new Event("academia:flush"));          // el cuaderno guarda lo que tenga pendiente
  const uid = encodeURIComponent(s.user.id);
  for (let attempt = 0; attempt < 4; attempt++){
    const rows = await sbFetch("/rest/v1/" + SYNC_TABLE + "?select=data,rev&user_id=eq." + uid);
    const row = Array.isArray(rows) && rows[0] ? rows[0] : null;
    let remote = null;
    if (row){ try{ remote = syncable(sanitize(row.data)); }catch(_){ remote = null; } }
    const local = syncable(S);
    const merged = remote ? syncable(sanitize(mergeStates(readBase(s.user.id), local, remote))) : local;
    if (!same(merged, local)){
      if (editing()){ setSyncState("pending"); syncSchedule(15000); return; }   // no pisar lo que estás escribiendo
      applyMerged(merged);
    }
    if (!remote || !same(merged, remote)){
      if (!row){
        try{ await sbFetch("/rest/v1/" + SYNC_TABLE, {method: "POST", headers: {Prefer: "return=minimal"}, body: {user_id: s.user.id, data: merged, rev: 1}}); }
        catch(e){ if (e.status === 409) continue; throw e; }
      }else{
        const rev = Number(row.rev) || 0;
        const upd = await sbFetch("/rest/v1/" + SYNC_TABLE + "?user_id=eq." + uid + "&rev=eq." + rev,
          {method: "PATCH", headers: {Prefer: "return=representation"}, body: {data: merged, rev: rev + 1, updated_at: new Date().toISOString()}});
        if (!Array.isArray(upd) || !upd.length) continue;        // otro dispositivo guardó antes: se vuelve a combinar
      }
    }
    writeBase(s.user.id, merged);
    SYNC.lastOk = Date.now(); setSyncState("ok");
    return;
  }
  throw new Error("Hubo cambios simultáneos en otro dispositivo; se reintentará.");
}
function syncNow(){
  if (!syncConfigured() || !readSession()) return Promise.resolve();
  clearTimeout(SYNC.timer); SYNC.timer = null;
  if (SYNC.running){ SYNC.again = true; return SYNC.running; }
  setSyncState("syncing");
  SYNC.running = (async () => {
    try{
      do{ SYNC.again = false; await syncCycle(); } while (SYNC.again);
    }catch(e){
      if (e.auth) setSyncState("idle");
      else { setSyncState(e.network ? "offline" : "error", e.message); syncSchedule(e.network ? 60000 : 30000); }
    }finally{ SYNC.running = null; }
  })();
  return SYNC.running;
}
function syncSchedule(ms = 4000){
  if (!syncConfigured() || !readSession()) return;
  clearTimeout(SYNC.timer);
  SYNC.timer = setTimeout(syncNow, ms);
}
/* app.js llama a esto en cada save(). */
function syncOnSave(){
  if (SYNC.applying || !syncConfigured() || !readSession()) return;
  if (SYNC.running){ SYNC.again = true; return; }      // cambió algo durante la sincronización: otra vuelta
  if (SYNC.state === "ok") setSyncState("pending");
  syncSchedule();
}

/* ---------- Inicio de sesión con código por correo ---------- */
async function syncSendCode(email){
  await sbFetch("/auth/v1/otp?redirect_to=" + encodeURIComponent(location.origin + location.pathname),
    {method: "POST", auth: false, body: {email, create_user: true}});
  writeJSON(SYNC_PEND_KEY, {email, at: Date.now()});
}
/* Acepta el enlace del correo pegado (se canjea su token sin abrirlo, útil en la app instalada)
   o un código numérico si algún día las plantillas lo incluyen. */
const LINK_TYPES = ["magiclink", "signup", "email", "invite"];
function parseLoginInput(input){
  const v = String(input || "").trim();
  if (/^\d{6,10}$/.test(v.replace(/\s/g, ""))) return {token: v.replace(/\s/g, "")};
  let u; try{ u = new URL(v); }catch(_){ return null; }
  const th = u.searchParams.get("token") || u.searchParams.get("token_hash");
  if (!th || !/^[\w-]{8,200}$/.test(th)) return null;
  const t = u.searchParams.get("type");
  return {token_hash: th, type: LINK_TYPES.includes(t) ? t : "email"};
}
async function syncVerify(email, input){
  const p = parseLoginInput(input);
  if (!p) throw new Error("Eso no parece el enlace del correo. Mantén presionado el enlace, elige «Copiar enlace» y pégalo completo.");
  const body = p.token_hash ? {type: p.type, token_hash: p.token_hash} : {type: "email", email, token: p.token};
  let d;
  try{ d = await sbFetch("/auth/v1/verify", {method: "POST", auth: false, body}); }
  catch(e){ if (e.status === 403 || e.code === "otp_expired") throw new Error("Ese enlace ya se usó o venció (duran 1 hora y sirven una sola vez). Pide uno nuevo."); throw e; }
  if (!d || !d.access_token || !d.user) throw new Error("Respuesta inesperada del servidor.");
  storeSession(d); writeJSON(SYNC_PEND_KEY, null);
}
async function syncSignOut(){
  const s = readSession();
  if (s) try{ await fetch(SYNC_CFG.url + "/auth/v1/logout", {method: "POST", headers: {apikey: SYNC_CFG.key, Authorization: "Bearer " + s.access_token}}); }catch(_){}
  signOutLocal("");
}
/* Si se abrió el enlace del correo en este navegador, los tokens llegan en el hash (#access_token=…). */
function syncHandleRedirect(){
  const hs = location.hash || "";
  if (!/[#&](access_token|error_description)=/.test(hs)) return;
  const p = new URLSearchParams(hs.slice(1));
  history.replaceState(null, "", location.pathname + location.search + "#panel");
  if (!syncConfigured()) return;
  if (p.get("error_description")){ SYNC.loginMsg = "El enlace del correo no sirvió (" + p.get("error_description") + "). Pide un código nuevo."; return; }
  const at = p.get("access_token"), rt = p.get("refresh_token");
  if (!at || !rt) return;
  (async () => {
    try{
      const user = await sbFetch("/auth/v1/user", {auth: false, headers: {Authorization: "Bearer " + at}});
      if (!user || typeof user.id !== "string") throw new Error("No se pudo confirmar la sesión. Pide un enlace nuevo.");
      storeSession({access_token: at, refresh_token: rt, expires_at: p.get("expires_at"), expires_in: p.get("expires_in")}, user);
      writeJSON(SYNC_PEND_KEY, null); toast("☁ Sesión iniciada"); drawSyncCard(); syncNow();
    }catch(e){ SYNC.loginMsg = e.message; drawSyncCard(); }
  })();
}

/* ---------- Interfaz ---------- */
function ago(ms){
  const s = Math.round((Date.now() - ms) / 1000);
  if (s < 60) return "hace un momento";
  if (s < 3600) return "hace " + Math.round(s / 60) + " min";
  return "a las " + new Date(ms).toLocaleTimeString([], {hour: "2-digit", minute: "2-digit"});
}
function syncStatusText(){
  switch (SYNC.state){
    case "syncing": return "⏳ Sincronizando…";
    case "ok": return "✔ Sincronizado " + ago(SYNC.lastOk);
    case "pending": return "● Cambios por subir…";
    case "offline": return "⚠ Sin conexión: se sincronizará al volver.";
    case "error": return "⚠ " + (SYNC.msg || "No se pudo sincronizar") + " (se reintentará)";
    default: return "";
  }
}
function setSyncState(state, msg){
  SYNC.state = state; SYNC.msg = msg || "";
  const el = document.getElementById("syncStatus"); if (el) el.textContent = syncStatusText();
  const mini = document.getElementById("syncMini"); if (mini) mini.textContent = syncMiniText();
}
function syncMiniText(){
  return SYNC.state === "ok" ? "☁ Sincronizado" : SYNC.state === "syncing" ? "☁ Sincronizando…" :
    SYNC.state === "offline" ? "☁ Sin conexión" : SYNC.state === "error" ? "☁ Error al sincronizar" : "☁ Pendiente";
}
/* Línea pequeña en el resumen de la barra lateral (solo con sesión iniciada). */
function syncBadge(){
  if (!syncConfigured() || !readSession()) return null;
  return h("div", {class: "small muted mt", id: "syncMini", title: "Sincronización entre dispositivos"}, syncMiniText());
}
/* Tarjeta del Panel. */
function syncCard(){
  if (!syncConfigured()) return null;
  SYNC.cardEl = h("div", {class: "card mt2", id: "syncCard"});
  drawSyncCard();
  return SYNC.cardEl;
}
function drawSyncCard(){
  const c = SYNC.cardEl; if (!c) return;
  c.textContent = "";
  c.append(h("h3", null, "☁ Sincronización entre dispositivos"));
  const msg = h("p", {class: "small", role: "status", "aria-live": "polite", style: "margin:8px 0 0"}, SYNC.loginMsg);
  const s = readSession();
  if (s){
    c.append(h("p", {class: "muted small", style: "margin-top:0"},
      "Conectado como ", h("b", null, s.user.email || "tu cuenta"), ". Tu avance se guarda en este dispositivo y en la nube, y se combina con el de tus otros dispositivos sin perder nada."),
      h("p", {class: "small", id: "syncStatus", role: "status", "aria-live": "polite"}, syncStatusText()),
      h("div", {class: "row"},
        h("button", {class: "btn primary", type: "button", onclick: () => syncNow()}, "⟳ Sincronizar ahora"),
        h("button", {class: "btn", type: "button", onclick: async () => {
          if (!await ask("Se cerrará la sesión en este dispositivo. Tu progreso local se conserva, pero dejará de sincronizarse. ¿Continuar?", "Cerrar sesión")) return;
          await syncSignOut(); toast("Sesión cerrada");
        }}, "Cerrar sesión")));
    return;
  }
  const pend = readPending();
  c.append(h("p", {class: "muted small", style: "margin-top:0"},
    "Entra con tu correo en cada dispositivo (celular, PC…) y tu avance se mantendrá igual en todos. Te llegará un enlace para entrar, sin contraseña. Si estudiaste en varios a la vez, se combina sin perder nada."));
  if (!pend){
    const email = h("input", {type: "email", required: true, autocomplete: "email", placeholder: "tu@correo.com", "aria-label": "Correo electrónico", style: "flex:1;min-width:200px"});
    const btn = h("button", {class: "btn primary", type: "submit"}, "Enviarme el enlace");
    c.append(h("form", {class: "row", onsubmit: async e => {
      e.preventDefault(); const v = email.value.trim().toLowerCase();
      if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(v)){ msg.textContent = "Escribe un correo válido."; return; }
      btn.disabled = true; msg.textContent = "Enviando…";
      try{ await syncSendCode(v); SYNC.loginMsg = ""; drawSyncCard(); }
      catch(err){ msg.textContent = err.message; btn.disabled = false; }
    }}, email, btn), msg);
    return;
  }
  const standalone = (window.matchMedia && matchMedia("(display-mode: standalone)").matches) || navigator.standalone === true;
  const link = h("input", {type: "text", required: true, autocomplete: "off", autocapitalize: "off", spellcheck: "false",
    placeholder: "Pega aquí el enlace del correo", "aria-label": "Enlace o código recibido por correo", style: "flex:1;min-width:200px"});
  const btn = h("button", {class: "btn primary", type: "submit"}, "Entrar");
  c.append(h("p", {class: "small", style: "margin:0 0 6px"}, "📧 Te enviamos un enlace a ", h("b", null, pend), ". Si no llega en un par de minutos, revisa la carpeta de spam."),
    standalone
      ? h("p", {class: "small", style: "margin:0 0 8px"}, h("b", null, "Como usas la academia instalada como app: "),
          "en el correo ", h("b", null, "no toques"), " el enlace. Mantenlo presionado, elige «Copiar enlace» y pégalo aquí abajo.")
      : h("p", {class: "small", style: "margin:0 0 8px"}, "Ábrelo ", h("b", null, "en este mismo dispositivo y navegador"),
          " y toca el enlace: volverás aquí con la sesión iniciada. También puedes mantenerlo presionado, copiarlo y pegarlo aquí abajo."),
    h("form", {class: "row", onsubmit: async e => {
      e.preventDefault(); const v = link.value.trim();
      if (!v){ msg.textContent = "Pega el enlace del correo."; return; }
      btn.disabled = true; msg.textContent = "Verificando…";
      try{ await syncVerify(pend, v); SYNC.loginMsg = ""; toast("☁ Sesión iniciada"); drawSyncCard(); updateChrome(); syncNow(); }
      catch(err){ msg.textContent = err.message; btn.disabled = false; }
    }}, link, btn),
    msg,
    h("div", {class: "row mt"},
      h("button", {class: "btn sm", type: "button", onclick: () => { writeJSON(SYNC_PEND_KEY, null); SYNC.loginMsg = ""; drawSyncCard(); }}, "Usar otro correo / reenviar")));
}

/* ---------- Arranque (lo llama app.js antes del primer route()) ---------- */
function syncInit(){
  syncHandleRedirect();
  if (!syncConfigured()) return;
  document.addEventListener("visibilitychange", () => {
    if (!readSession()) return;
    if (document.visibilityState === "visible"){ if (Date.now() - SYNC.lastOk > 20000) syncNow(); }
    else if (SYNC.timer || SYNC.state === "pending") syncNow();       // sube lo pendiente al salir de la app
  });
  window.addEventListener("online", () => syncNow());
  window.addEventListener("storage", e => {                          // sesión iniciada o cerrada en otra pestaña
    if (e.key !== SYNC_SESSION_KEY) return;
    SYNC.loginMsg = ""; drawSyncCard(); if (typeof updateChrome === "function") updateChrome();
    if (readSession()) syncNow();
  });
  setInterval(() => { if (document.visibilityState === "visible" && readSession() && !SYNC.running) syncNow(); }, 120000);
  setTimeout(syncNow, 300);
}
