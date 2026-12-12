"use strict";
/* =====================================================================
   UTILIDADES
   ===================================================================== */
const $ = (s, r=document) => r.querySelector(s);
function h(tag, props, ...kids){
  const e = document.createElement(tag);
  for (const [k,v] of Object.entries(props||{})){
    if (v===false || v==null) continue;
    if (k==="class") e.className = v;
    else if (k==="value" || k==="checked" || k==="disabled" || k==="selected") e[k] = v;
    else if (k.startsWith("on") && typeof v==="function") e.addEventListener(k.slice(2), v);
    else e.setAttribute(k, v===true ? "" : String(v));
  }
  for (const kid of kids.flat(Infinity)){
    if (kid==null || kid===false) continue;
    e.append(kid.nodeType ? kid : document.createTextNode(String(kid)));
  }
  return e;
}
const pad = n => String(n).padStart(2,"0");
const fmt = d => d.getFullYear()+"-"+pad(d.getMonth()+1)+"-"+pad(d.getDate());
const parseDay = s => { const [y,m,d] = s.split("-").map(Number); return new Date(y,m-1,d); };
const pct = (a,b) => b ? Math.round(a*100/b) : 0;
const DAY_RE = /^\d{4}-\d{2}-\d{2}$/;
const validDay = d => typeof d==="string" && DAY_RE.test(d) && fmt(parseDay(d))===d;
const addDays = (d, n) => { const x = new Date(d.getFullYear(), d.getMonth(), d.getDate()); x.setDate(x.getDate()+n); return x; };
const SRS_STEPS = [1,3,7,21,60];   // intervalos del repaso espaciado, en días

function toast(msg){
  const t = h("div",null,msg); $("#toast").append(t); setTimeout(()=>t.remove(), 2800);
}
function ask(msg, okLabel="Aceptar"){
  return new Promise(res=>{
    const d = $("#dlg"); $("#dlgMsg").textContent = msg; $("#dlgOk").textContent = okLabel;
    d.addEventListener("close", ()=>res(d.returnValue==="yes"), {once:true});
    if (typeof d.showModal === "function") d.showModal(); else res(false);
  });
}
async function copyText(t){
  try{ if (navigator.clipboard && window.isSecureContext){ await navigator.clipboard.writeText(t); return true; } }catch(e){}
  const ta = h("textarea",{style:"position:fixed;opacity:0;left:-999px"}); ta.value = t; document.body.append(ta); ta.select();
  let ok=false; try{ ok = document.execCommand("copy"); }catch(e){} ta.remove(); return ok;
}
function download(name, text, mime){
  const url = URL.createObjectURL(new Blob([text],{type:mime}));
  const a = h("a",{href:url,download:name}); document.body.append(a); a.click(); a.remove();
  setTimeout(()=>URL.revokeObjectURL(url), 1000);
}
function shuffle(arr){
  const a = [...arr];
  for (let i=a.length-1;i>0;i--){ const j = Math.floor(Math.random()*(i+1)); [a[i],a[j]] = [a[j],a[i]]; }
  return a;
}
/* Baraja las opciones de una pregunta y recalcula el índice correcto. */
function shuffleOptions(q){
  const order = shuffle(q.o.map((_,i)=>i));
  return {...q, o:order.map(i=>q.o[i]), a:order.indexOf(q.a)};
}
function copyBtn(text, label="Copiar"){
  const b = h("button",{class:"btn sm",type:"button","aria-label":"Copiar: "+text,onclick:async()=>{
    const ok = await copyText(text); b.textContent = ok ? "✔ Copiado" : "Pulsa Ctrl+C"; setTimeout(()=>{ b.textContent = label; }, 2000); }}, label);
  return b;
}
function cmdBox(cmd, caption){
  return h("div",{class:"cmdbox"}, caption ? h("small",{class:"muted"},caption) : null,
    h("div",{class:"cmdrow"},h("pre",{class:"cmd"},h("code",null,cmd)),copyBtn(cmd)));
}
function bar(p, cls=""){ const b = h("div",{class:"bar "+cls,role:"progressbar","aria-valuemin":0,"aria-valuemax":100,"aria-valuenow":p}); b.append(h("i",{style:"width:"+p+"%"})); return b; }

/* =====================================================================
   ESTADO + PERSISTENCIA (localStorage con respaldo en memoria)
   ===================================================================== */
const KEY = "academia_ingenieria_software_v1";
let storageOK = true;
/* Campos añadidos después de la v1 (reads, last, srs, sessions, pomo) son opcionales:
   un respaldo antiguo sin ellos se importa sin perder nada. */
const defState = () => ({version:1, modules:{}, projects:{}, quiz:{}, notes:{}, days:[], theme:null, reads:{}, last:"", srs:{}, sessions:{}, pomo:{preset:"50",cat:"p"}});

function sanitize(raw){
  const s = defState();
  if (!raw || typeof raw!=="object" || Array.isArray(raw)) throw new Error("El archivo no contiene un objeto de progreso.");
  if (raw.version!==1) throw new Error("Versión de respaldo no compatible (se esperaba 1).");
  if (raw.modules && typeof raw.modules==="object")
    for (const [k,v] of Object.entries(raw.modules)) if (MIDS.has(k) && (v===1||v===2)) s.modules[k]=v;
  if (raw.projects && typeof raw.projects==="object")
    for (const [k,v] of Object.entries(raw.projects)){
      if (!PIDS.has(k) || !v || typeof v!=="object") continue;
      const st = (v.status===1||v.status===2) ? v.status : 0;
      const repo = typeof v.repo==="string" ? v.repo.slice(0,300) : "";
      const checks = Array.isArray(v.checks) ? v.checks.filter(c=>typeof c==="string" && /^[ma]\d{1,2}$/.test(c)).slice(0,60) : [];
      if (st||repo||checks.length) s.projects[k] = {status:st, repo, checks:[...new Set(checks)]};
    }
  if (raw.quiz && typeof raw.quiz==="object")
    for (const [k,v] of Object.entries(raw.quiz)){
      const n = Number(k);
      if (!(n>=1 && n<=6) || !v || typeof v!=="object") continue;
      const total = Q[n].length, best = Number(v.best), last = Number(v.last), att = Number(v.attempts);
      if (Number.isInteger(best) && best>=0 && best<=total)
        s.quiz[n] = {best, last: Number.isInteger(last)&&last>=0&&last<=total ? last : best, attempts: Number.isInteger(att)&&att>0&&att<100000 ? att : 1};
    }
  if (raw.notes && typeof raw.notes==="object")
    for (const [k,v] of Object.entries(raw.notes)) if (/^[1-6]$/.test(k) && typeof v==="string" && v) s.notes[k]=v.slice(0,300000);
  if (Array.isArray(raw.days))
    s.days = [...new Set(raw.days.filter(d=>typeof d==="string" && DAY_RE.test(d)))].sort().slice(-3660);
  s.theme = (raw.theme==="dark"||raw.theme==="light") ? raw.theme : null;
  const DOC_RE = /^(?:[\w\-]+\/)*[\w\-]+\.md$/;
  if (raw.reads && typeof raw.reads==="object" && !Array.isArray(raw.reads))
    for (const [k,v] of Object.entries(raw.reads).slice(0,300)){
      if (!DOC_RE.test(k) || !Array.isArray(v)) continue;
      const ids = [...new Set(v.filter(x=>typeof x==="string" && x.length>0 && x.length<=200))].slice(0,300);
      if (ids.length) s.reads[k] = ids;
    }
  if (typeof raw.last==="string" && DOC_RE.test(raw.last)) s.last = raw.last;
  const count = x => Number.isInteger(x) && x>=0 && x<1e6 ? x : 0;
  if (raw.srs && typeof raw.srs==="object" && !Array.isArray(raw.srs))
    for (const [k,v] of Object.entries(raw.srs)){
      if (!QIDS.has(k) || !v || typeof v!=="object" || Array.isArray(v)) continue;
      const lvl = Number.isInteger(v.lvl) && v.lvl>=0 && v.lvl<SRS_STEPS.length ? v.lvl : 0;
      s.srs[k] = {lvl, due: validDay(v.due) ? v.due : fmt(new Date()), ok:count(v.ok), ko:count(v.ko)};
    }
  if (raw.sessions && typeof raw.sessions==="object" && !Array.isArray(raw.sessions)){
    const mins = x => { const n = Number(x); return Number.isFinite(n) && n>0 ? Math.min(1440, Math.round(n)) : 0; };
    for (const k of Object.keys(raw.sessions).filter(validDay).sort().slice(-3660)){
      const v = raw.sessions[k]; if (!v || typeof v!=="object") continue;
      const p = mins(v.p), t = mins(v.t); if (p || t) s.sessions[k] = {p, t};
    }
  }
  if (raw.pomo && typeof raw.pomo==="object")
    s.pomo = {preset: raw.pomo.preset==="25" ? "25" : "50", cat: raw.pomo.cat==="t" ? "t" : "p"};
  return s;
}
function loadState(){
  try{ const r = localStorage.getItem(KEY); if (r) return sanitize(JSON.parse(r)); }
  catch(e){
    if (e && e.name==="SecurityError") storageOK=false;
    else { console.error("Progreso guardado ilegible; se conserva una copia de rescate.", e);
      try{ const r = localStorage.getItem(KEY); if (r) localStorage.setItem(KEY+"_rescate", r); }catch(_){} }
  }
  return defState();
}
let S = loadState();
function save(){
  try{ localStorage.setItem(KEY, JSON.stringify(S)); if(!storageOK){ storageOK=true; } }
  catch(e){ storageOK=false; }
  updateChrome();
  if (typeof syncOnSave==="function") syncOnSave();
}
function touchToday(){ const t = fmt(new Date()); if (!S.days.includes(t)){ S.days.push(t); S.days.sort(); } }

/* =====================================================================
   CÁLCULOS DE PROGRESO
   ===================================================================== */
function phaseStats(n){
  const ms = M.filter(m=>m.p===n);
  const done = ms.filter(m=>S.modules[m.id]===2).length;
  const prog = ms.filter(m=>S.modules[m.id]===1).length;
  return {total:ms.length, done, prog, pct:pct(done,ms.length)};
}
function overall(){
  const done = M.filter(m=>S.modules[m.id]===2).length;
  return {done, total:M.length, pct:pct(done,M.length)};
}
function employable(){
  const ms = M.filter(m=>m.p<=4); const done = ms.filter(m=>S.modules[m.id]===2).length;
  return {done, total:ms.length, pct:pct(done,ms.length), unlocked: done===ms.length};
}
function projectsDone(){ return PR.filter(p=>(S.projects[p.id]||{}).status===2).length; }
function streaks(){
  const set = new Set(S.days); let cur = 0; const d = new Date();
  if (!set.has(fmt(d))) d.setDate(d.getDate()-1);
  while (set.has(fmt(d))){ cur++; d.setDate(d.getDate()-1); }
  let best=0, run=0, prev=null;
  for (const s of [...set].sort()){
    const dt = parseDay(s);
    run = (prev && Math.round((dt-prev)/864e5)===1) ? run+1 : 1;
    if (run>best) best=run; prev=dt;
  }
  return {cur, best};
}

/* --- Repaso espaciado (SRS): un fallo reinicia a 1 día, un acierto avanza un intervalo --- */
function srsGrade(st, qid, correct, now=new Date()){
  const prev = st.srs[qid];
  const lvl = !correct ? 0 : (prev ? Math.min(prev.lvl+1, SRS_STEPS.length-1) : 0);
  st.srs[qid] = {lvl, due: fmt(addDays(now, SRS_STEPS[lvl])), ok:(prev?prev.ok:0)+(correct?1:0), ko:(prev?prev.ko:0)+(correct?0:1)};
}
function srsDue(st, today=fmt(new Date())){
  return Object.entries(st.srs||{}).filter(([id,r])=>r.due<=today && (typeof QIDS==="undefined" || QIDS.has(id))).sort((a,b)=>a[1].due.localeCompare(b[1].due)).map(([id])=>id);
}
/* --- Sesiones de estudio: minutos por día y categoría (p = Práctica, t = Teoría) --- */
function sessionTotals(st, from=""){
  let p = 0, t = 0;
  for (const [d,v] of Object.entries(st.sessions||{})) if (d>=from){ p += v.p||0; t += v.t||0; }
  return {p, t};
}
function logMinutes(cat, mins, day=fmt(new Date())){
  const s = S.sessions[day] || (S.sessions[day] = {p:0, t:0});
  s[cat] = Math.min(1440, (s[cat]||0) + mins);
  touchToday(); save();
}
/* Intensidad del mapa de calor: 0 sin estudio · 1 <30 min · 2 30–59 · 3 60–119 · 4 ≥120 */
function heatLevel(mins, studied){
  if (mins>=120) return 4; if (mins>=60) return 3; if (mins>=30) return 2;
  return (mins>0 || studied) ? 1 : 0;
}

/* =====================================================================
   NAVEGACIÓN
   ===================================================================== */
const VIEWS = [
 ["panel","▦","Panel de progreso"],["malla","☰","Malla curricular"],["biblioteca","▤","Biblioteca"],
 ["quizzes","?","Quizzes"],["proyectos","◆","Proyectos"],["cheatsheet",">_","Cheatsheet"],["lecciones","📖","Lecciones"],["cuaderno","✎","Cuaderno técnico"]
];
const UI = { malla:{phase:0,state:"all",cat:"all",q:"",focus:""}, lib:{phase:0,type:"all",q:""}, quiz:null, quizCfg:null, cheat:"Git", cheatQ:"", notePhase:1, noteMode:"edit" };

function buildNav(){
  const nav = $("#nav"); nav.textContent="";
  for (const [id,ico,label] of VIEWS)
    nav.append(h("button",{type:"button","data-view":id,onclick:()=>{ location.hash = id; }}, h("span",{class:"ico"},ico), label));
}
function currentView(){ const id = location.hash.replace("#","").split("/")[0]; return VIEWS.some(v=>v[0]===id) ? id : "panel"; }
const leaveHooks = [];
function onLeave(fn){ leaveHooks.push(fn); }
function route(){
  while (leaveHooks.length){ try{ leaveHooks.pop()(); }catch(e){ console.error(e); } }
  const id = currentView();
  for (const b of $("#nav").children) b.toggleAttribute("aria-current", false), b.removeAttribute("aria-current");
  const cur = $("#nav").querySelector('[data-view="'+id+'"]'); if (cur) cur.setAttribute("aria-current","page");
  const v = $("#view"); v.textContent="";
  if (!storageOK) v.append(h("div",{class:"warnbox",role:"alert"},"⚠ Tu navegador no permite guardar datos locales (modo privado o permisos). El progreso solo durará esta sesión: usa «Exportar JSON» para respaldarlo."));
  ({panel:viewPanel,malla:viewMalla,biblioteca:viewLib,quizzes:viewQuiz,proyectos:viewProj,cheatsheet:viewCheat,lecciones:viewLecciones,cuaderno:viewNotes})[id](v);
  updateChrome();
  window.scrollTo(0,0);
  if (isNarrow()) closeDrawer(false);
}
function updateChrome(){
  const o = overall(), st = streaks(), mini = $("#mini"); mini.textContent="";
  mini.append(h("div",{class:"row spread small"},h("span",null,"Progreso global"),h("b",null,o.pct+"%")), bar(o.pct),
    h("div",{class:"row spread small mt"},h("span",null,"🔥 Racha"),h("b",null,st.cur+" d")));
  if (typeof syncBadge==="function"){ const sb = syncBadge(); if (sb) mini.append(sb); }
  const tp = $("#tbPct"), ts = $("#tbStreak");
  if (tp){ tp.textContent = o.pct+"%"; tp.title = "Progreso global: "+o.done+" de "+o.total+" módulos"; }
  if (ts){ ts.textContent = "🔥 "+st.cur; ts.title = "Racha actual: "+st.cur+" días"; }
}
function applyTheme(){
  const t = S.theme || (window.matchMedia && matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light");
  document.documentElement.setAttribute("data-theme", t);
}

/* =====================================================================
   VISTA: PANEL
   ===================================================================== */
function viewPanel(v){
  const o = overall(), e = employable(), st = streaks(), pd = projectsDone();
  v.append(h("h1",{class:"page-title"},"Panel de progreso"),
    h("p",{class:"lead"},"Tu avance a lo largo de las 6 fases (18–24 meses). Todo se guarda en este navegador; exporta un respaldo JSON con frecuencia."));

  const qTaken = Object.values(S.quiz).length, dueN = srsDue(S).length;
  const next = M.find(m=>S.modules[m.id]===1) || M.find(m=>S.modules[m.id]!==2);
  v.append(h("div",{class:"grid g4"},
    h("div",{class:"card stat"},h("div",{class:"num"},o.pct+"%"),h("div",{class:"lbl"},"Progreso global ("+o.done+"/"+o.total+" módulos)"),h("div",{class:"mt"},bar(o.pct,"big"))),
    h("div",{class:"card stat"},h("div",{class:"num"},"🔥 "+st.cur),h("div",{class:"lbl"},"Racha actual (días) · mejor: "+st.best),
      h("div",{class:"mt"},h("button",{class:"btn sm",type:"button",onclick:()=>{ touchToday(); save(); toast("Estudio de hoy registrado ✔"); route(); }},"Registrar estudio de hoy"))),
    h("div",{class:"card stat"},h("div",{class:"num"},pd+"/"+PR.length),h("div",{class:"lbl"},"Proyectos de portafolio completados"),h("div",{class:"mt"},h("a",{href:"#proyectos"},"Ver proyectos →"))),
    h("div",{class:"card stat"+(dueN?" hot":"")},h("div",{class:"num"},"🔁 "+dueN),h("div",{class:"lbl"},"Repasos pendientes hoy · quizzes de fase: "+qTaken+"/6"),
      h("div",{class:"mt"},h("button",{class:"btn sm"+(dueN?" primary":""),type:"button",onclick:()=>openQuiz(dueN ? {kind:"srs"} : {kind:"phase",phase:(next?next.p:1),mod:""})},dueN ? "Repasar ahora ("+dueN+")" : "Practicar un quiz")))
  ));

  /* Hito empleable + pista de fases */
  const trk = h("div",{class:"track"});
  for (const p of PH){ const s = phaseStats(p.n);
    trk.append(h("div",{class:"seg"+(p.milestone?" hito":"")}, bar(s.pct, s.pct===100?"ok":""), h("small",null,"F"+p.n+(p.milestone?" ★":""))));
  }
  const banner = h("div",{class:"hito-banner"+(e.unlocked?" on":"")},
    h("div",{style:"font-size:28px"},e.unlocked?"🎓":"★"),
    h("div",null,h("b",null,e.unlocked ? "¡Nivel Empleable desbloqueado!" : "Hito: Nivel Empleable (fin de Fase 4)"),
      h("div",{class:"small muted"},e.unlocked ? "Completaste todos los módulos de las Fases 1–4. Publica tu SaaS y empieza a postular mientras sigues con la Fase 5." :
        "Faltan "+(e.total-e.done)+" módulos de las Fases 1–4 ("+e.pct+"% completado). Meta aproximada: mes 12–15.")));
  v.append(h("div",{class:"card mt2"},h("h3",null,"Ruta completa y hito de empleabilidad"),trk,banner));

  /* Fases */
  v.append(h("h2",{class:"mt2",style:"font-size:18px"},"Progreso por fase"));
  const g = h("div",{class:"grid g2 mt"});
  for (const p of PH){ const s = phaseStats(p.n);
    g.append(h("div",{class:"card"},
      h("div",{class:"row spread"},h("b",null,"Fase "+p.n),h("span",{class:"row"},p.milestone?h("span",{class:"badge warn"},"★ EMPLEABLE"):null,h("span",{class:"badge"},p.months))),
      h("div",{style:"margin:6px 0 10px"},p.name),bar(s.pct,s.pct===100?"ok":""),
      h("div",{class:"row spread small muted mt"},h("span",null,s.done+"/"+s.total+" módulos"+(s.prog?" · "+s.prog+" en curso":"")),h("b",null,s.pct+"%")),
      h("div",{class:"row mt"},h("button",{class:"btn sm",type:"button",onclick:()=>{ UI.malla.phase=p.n; location.hash="malla"; }},"Ver módulos"),
        h("button",{class:"btn sm",type:"button",onclick:()=>openQuiz({kind:"phase",phase:p.n,mod:""})},"Quiz"),
        h("a",{class:"btn sm",href:"#lecciones/fases/fase_0"+p.n+"/README_FASE.md"},"📖 Lecciones"))));
  }
  v.append(g);

  /* Siguiente módulo + actividad (4 niveles de intensidad según minutos) */
  const set = new Set(S.days), td = fmt(new Date());
  let mins28 = 0;
  const heat = h("div",{class:"heat",role:"img"});
  for (let i=27;i>=0;i--){ const k = fmt(addDays(new Date(), -i)), ss = S.sessions[k], mins = ss ? ss.p+ss.t : 0; mins28 += mins;
    const lvl = heatLevel(mins, set.has(k));
    heat.append(h("i",{class:"l"+lvl+(k===td?" today":""),title:k+(mins ? " · "+mins+" min" : set.has(k) ? " · estudiaste" : " · sin registro")})); }
  heat.setAttribute("aria-label","Actividad de los últimos 28 días: "+[...heat.children].filter(x=>!x.classList.contains("l0")).length+" días con estudio, "+mins28+" minutos registrados");
  const legend = h("div",{class:"heat-legend small muted"},"Menos",[0,1,2,3,4].map(l=>h("i",{class:"l"+l})),"Más · niveles: <30, 30–59, 60–119 y ≥120 min");
  v.append(h("div",{class:"grid g2 mt2"},
    h("div",{class:"card"},h("h3",null,"Siguiente paso sugerido"),
      next ? h("div",null,h("div",null,h("b",null,"Fase "+next.p+" · "+next.title)),h("p",{class:"muted small"},next.desc),
        h("button",{class:"btn primary sm",type:"button",onclick:()=>{ UI.malla.phase=next.p; UI.malla.q=""; UI.malla.state="all"; UI.malla.cat="all"; location.hash="malla"; }},"Ir a la malla")) :
        h("p",null,"🏆 ¡Completaste toda la malla! Mantén tus proyectos vivos y contribuye a Open Source.")),
    h("div",{class:"card"},h("h3",null,"Actividad (últimos 28 días)"),heat,legend)));

  /* Equilibrio Práctica / Teoría (regla 70/30) + registro rápido */
  const tot = sessionTotals(S, fmt(addDays(new Date(), -27))), all = tot.p + tot.t, pp = pct(tot.p, all), today = S.sessions[td] || {p:0,t:0};
  const balance = all ? h("div",null,
      h("div",{class:"balance",role:"img","aria-label":"Práctica "+pp+" %, teoría "+(100-pp)+" %; meta 70/30"},h("i",{class:"bp",style:"width:"+pp+"%"}),h("i",{class:"bt",style:"width:"+(100-pp)+"%"}),h("span",{class:"goal",title:"Meta: 70 % práctica"})),
      h("div",{class:"row spread small mt"},h("span",null,h("b",{class:"c-p"},"■ Práctica "+pp+" %")," · "+tot.p+" min"),h("span",null,h("b",{class:"c-t"},"■ Teoría "+(100-pp)+" %")," · "+tot.t+" min")),
      h("p",{class:"small",style:"margin:8px 0 0"}, pp>=65 && pp<=80 ? "✅ Vas en línea con la meta 70/30." : pp>80 ? "Mucha práctica: asegúrate de leer la teoría que la sustenta (30 %)." : "⚠ Sube la práctica: laboratorios, proyectos y quizzes. La meta es 70 % práctica."))
    : h("p",{class:"small muted"},"Aún no registras tiempo. Usa el Pomodoro de la barra lateral o el registro rápido de abajo.");
  const minIn = h("input",{class:"inp",type:"number",min:1,max:600,step:1,value:25,"aria-label":"Minutos estudiados",style:"width:6.5em"});
  const catIn = h("select",{class:"inp","aria-label":"Tipo de actividad"},h("option",{value:"p"},"Práctica"),h("option",{value:"t"},"Teoría"));
  v.append(h("div",{class:"grid g2 mt2"},
    h("div",{class:"card"},h("h3",null,"Práctica vs. Teoría · últimos 28 días (meta 70/30)"),balance),
    h("div",{class:"card"},h("h3",null,"Registro rápido de tiempo"),
      h("p",{class:"small muted",style:"margin:0 0 10px"},"¿Estudiaste sin el Pomodoro? Anótalo aquí. Hoy llevas "+(today.p+today.t)+" min ("+today.p+" de práctica, "+today.t+" de teoría)."),
      h("form",{class:"row",onsubmit:e=>{ e.preventDefault(); const n = Math.round(Number(minIn.value));
        if (!(n>=1 && n<=600)){ toast("Escribe entre 1 y 600 minutos"); return; }
        logMinutes(catIn.value, n); toast("✔ "+n+" min de "+(catIn.value==="p"?"Práctica":"Teoría")+" registrados"); route(); }},
        minIn, h("span",{class:"small"},"min de"), catIn, h("button",{class:"btn primary sm",type:"submit"},"Registrar")))));

  /* Sincronización y respaldo */
  if (typeof syncCard==="function"){ const sc = syncCard(); if (sc) v.append(sc); }
  v.append(h("div",{class:"card mt2"},h("h3",null,"Respaldo de progreso (JSON)"),
    h("p",{class:"muted small",style:"margin-top:0"},"Incluye módulos, proyectos, enlaces, quizzes, notas y racha. Guarda el archivo en un repositorio privado o en la nube."),
    h("div",{class:"row"},
      h("button",{class:"btn primary",type:"button",onclick:exportJSON},"⬇ Exportar JSON"),
      h("button",{class:"btn",type:"button",onclick:()=>$("#importFile").click()},"⬆ Importar JSON"),
      h("button",{class:"btn danger",type:"button",onclick:resetAll},"Reiniciar todo"))));

  v.append(h("div",{class:"card mt2"},h("h3",null,"Documentos de la Academia"),
    h("div",{class:"row small"},
      ["00_GUIA_Y_HABITOS_BIG_TECH.md","MALLA_CURRICULAR_MAESTRA.md","recursos/BIBLIOTECA_UNIVERSIDADES.md","recursos/GLOSARIO_CS_INGENIERIA.md","recursos/CHEATSHEET_COMANDOS.md","plantillas_big_tech/DESIGN_DOC_RFC.md","plantillas_big_tech/CODE_REVIEW_CHECKLIST.md","plantillas_big_tech/BLAMELESS_POSTMORTEM.md","fases/fase_01/README_FASE.md"]
        .map(f=>h("a",{href:"#lecciones/"+f},f)))));
}
function exportJSON(){
  const payload = Object.assign({exportedAt:new Date().toISOString(), app:"academia-ingenieria-software"}, S);
  download("academia-progreso-"+fmt(new Date())+".json", JSON.stringify(payload,null,2), "application/json");
  toast("Respaldo exportado ✔");
}
async function resetAll(){
  if (!await ask("Se borrará TODO tu progreso, notas y enlaces de este navegador. ¿Continuar? (exporta un respaldo antes)","Borrar todo")) return;
  const theme = S.theme; S = defState(); S.theme = theme; save(); toast("Progreso reiniciado"); route();
}
function handleImport(ev){
  const f = ev.target.files && ev.target.files[0]; ev.target.value = "";
  if (!f) return;
  if (f.size > 8*1024*1024){ toast("Archivo demasiado grande (máx. 8 MB)"); return; }
  const rd = new FileReader();
  rd.onerror = () => toast("No se pudo leer el archivo");
  rd.onload = async () => {
    let next;
    try{ next = sanitize(JSON.parse(String(rd.result))); }
    catch(e){ toast("Importación fallida: "+(e.message||"JSON inválido")); return; }
    const nm = Object.keys(next.modules).length, np = Object.keys(next.projects).length;
    if (!await ask("Se reemplazará tu progreso actual por el del archivo ("+nm+" módulos con avance, "+np+" proyectos, "+next.days.length+" días de estudio). ¿Continuar?","Importar")) return;
    S = next; applyTheme(); save(); toast("Progreso importado ✔"); route();
  };
  rd.readAsText(f);
}

/* =====================================================================
   VISTA: MALLA CURRICULAR
   ===================================================================== */
function viewMalla(v){
  const f = UI.malla;
  v.append(h("h1",{class:"page-title"},"Malla curricular interactiva"),
    h("p",{class:"lead"},"Marca tu avance módulo a módulo. Haz clic en el estado para alternar Pendiente → En curso → Completado, o usa la casilla para completar."));
  const phaseSel = h("select",{"aria-label":"Filtrar por fase",onchange:e=>{ f.phase=Number(e.target.value); renderList(); }},
    h("option",{value:0},"Todas las fases"), PH.map(p=>h("option",{value:p.n,selected:f.phase===p.n},"Fase "+p.n+" · "+p.name.slice(0,34)+(p.name.length>34?"…":""))));
  const stSel = h("select",{"aria-label":"Filtrar por estado",onchange:e=>{ f.state=e.target.value; renderList(); }},
    [["all","Todos los estados"],["0","Pendiente"],["1","En curso"],["2","Completado"]].map(([k,l])=>h("option",{value:k,selected:f.state===k},l)));
  const catSel = h("select",{"aria-label":"Filtrar por categoría",onchange:e=>{ f.cat=e.target.value; renderList(); }},
    h("option",{value:"all"},"Todas las categorías"), CATS.map(c=>h("option",{value:c,selected:f.cat===c},c)));
  const q = h("input",{type:"search",placeholder:"Buscar módulo, tema o tecnología…","aria-label":"Buscar",value:f.q,oninput:e=>{ f.q=e.target.value; renderList(); }});
  const clear = h("button",{class:"btn sm",type:"button",onclick:()=>{ Object.assign(f,{phase:0,state:"all",cat:"all",q:""}); route(); }},"Limpiar filtros");
  v.append(h("div",{class:"filters"},q,phaseSel,stSel,catSel,clear));
  const list = h("div",{id:"mlist"}); v.append(list);

  function rowFor(m){
    const s = S.modules[m.id]||0, nq = Q[m.p].filter(q=>q.mod===m.id).length;
    const chk = h("input",{type:"checkbox",checked:s===2,"aria-label":"Completar: "+m.title,"data-f":m.id,onchange:e=>setModule(m.id, e.target.checked?2:0)});
    const btn = h("button",{class:"state-btn",type:"button","data-s":s,"data-f2":m.id,onclick:()=>setModule(m.id,(s+1)%3)},MSTATE[s]);
    return h("div",{class:"mod"+(s===2?" done":""),"data-id":m.id},
      chk,
      h("div",null,h("div",{class:"t"},m.title),h("div",{class:"small muted"},m.desc),
        h("div",{class:"row mt",style:"gap:6px"},h("span",{class:"badge acc"},m.cat),h("span",{class:"badge"},"≈ "+m.h+" h"),
          (MOD_DOCS[m.id]||[]).map(p=>h("a",{class:"btn sm",href:"#lecciones/"+p},"📖 Abrir lección")),
          nq ? h("button",{class:"btn sm",type:"button",onclick:()=>openQuiz({kind:"phase",phase:m.p,mod:m.id})},"🧠 Quiz ("+nq+")") : null),
        m.cat==="Práctica" ? cmdBox(verifyCmd(m.p), "Verifica los laboratorios de la fase en la terminal:") : null,
        h("details",null,h("summary",null,"Temas ("+m.topics.length+")"),h("ul",null,m.topics.map(t=>h("li",null,t))))),
      h("div",{class:"ctl"},btn));
  }
  function setModule(id,val){
    if (val===0) delete S.modules[id]; else S.modules[id]=val;
    touchToday(); save(); renderList(id);
  }
  function renderList(focusId){
    list.textContent="";
    const term = f.q.trim().toLowerCase(); let shown = 0;
    for (const p of PH){
      if (f.phase && f.phase!==p.n) continue;
      const ms = M.filter(m=>m.p===p.n && (f.state==="all" || String(S.modules[m.id]||0)===f.state) && (f.cat==="all" || m.cat===f.cat) &&
        (!term || (m.title+" "+m.desc+" "+m.cat+" "+m.topics.join(" ")+" "+p.name+" "+p.stack).toLowerCase().includes(term)));
      if (!ms.length) continue; shown += ms.length;
      const s = phaseStats(p.n);
      list.append(h("div",{class:"phase-h"},h("h2",null,"Fase "+p.n+" · "+p.name),p.milestone?h("span",{class:"badge warn"},"★ NIVEL EMPLEABLE al terminar"):null,
        h("span",{class:"badge"},p.months),h("span",{class:"small muted"},s.done+"/"+s.total+" · "+s.pct+"%"),h("a",{class:"btn sm",href:"#lecciones/fases/fase_0"+p.n+"/README_FASE.md"},"📖 Leer lecciones")),
        h("div",{style:"margin-bottom:10px"},bar(s.pct,s.pct===100?"ok":"")));
      ms.forEach(m=>list.append(rowFor(m)));
    }
    if (!shown) list.append(h("div",{class:"empty"},"Ningún módulo coincide con los filtros."));
    if (focusId){ const el = list.querySelector('[data-f="'+focusId+'"]'); if (el) el.focus(); }
    updateChrome();
  }
  renderList();
  if (f.focus){
    const row = list.querySelector('[data-id="'+f.focus+'"]'); f.focus = "";
    if (row){ requestAnimationFrame(()=>{ row.scrollIntoView({block:"center"}); row.classList.add("pulse"); const c = row.querySelector("[data-f]"); if (c) c.focus({preventScroll:true}); }); }
  }
}

/* =====================================================================
   VISTA: BIBLIOTECA
   ===================================================================== */
function viewLib(v){
  const f = UI.lib;
  v.append(h("h1",{class:"page-title"},"Biblioteca universitaria y de recursos"),
    h("p",{class:"lead"},"Cursos de MIT, Stanford, Harvard, Berkeley, CMU, Princeton, Oxford y Cambridge, libros clave y plataformas. Elige un curso principal por fase y usa el resto como apoyo."));
  const chips = h("div",{class:"row"});
  const drawChips = () => { chips.textContent="";
    [[0,"Todas"],...PH.map(p=>[p.n,"Fase "+p.n])].forEach(([n,l])=>chips.append(h("button",{class:"chip",type:"button","aria-pressed":f.phase===n,onclick:()=>{ f.phase=n; drawChips(); render(); }},l))); };
  drawChips();
  const typeSel = h("select",{"aria-label":"Tipo",onchange:e=>{ f.type=e.target.value; render(); }},h("option",{value:"all"},"Todos los tipos"),LTYPES.map(t=>h("option",{value:t,selected:f.type===t},t)));
  const q = h("input",{type:"search",placeholder:"Buscar por título, institución o tema…","aria-label":"Buscar recurso",value:f.q,oninput:e=>{ f.q=e.target.value; render(); }});
  v.append(chips, h("div",{class:"filters mt"},q,typeSel));
  const info = h("div",{class:"small muted",style:"margin-bottom:10px"}); const grid = h("div",{class:"grid g2"});
  v.append(info,grid);
  function render(){
    grid.textContent=""; const term = f.q.trim().toLowerCase(); let n=0;
    for (const [title,org,type,phases,desc,url] of LIB){
      if (f.phase && !phases.includes(f.phase)) continue;
      if (f.type!=="all" && type!==f.type) continue;
      if (term && !(title+" "+org+" "+desc+" "+type).toLowerCase().includes(term)) continue;
      n++;
      const href = url || ("https://duckduckgo.com/?q="+encodeURIComponent(title+" "+org));
      grid.append(h("div",{class:"card lib"},
        h("div",{class:"row spread"},h("span",{class:"badge acc"},type),h("span",{class:"row",style:"gap:4px"},phases.map(p=>h("span",{class:"badge"},"F"+p)))),
        h("h3",null,title),h("div",{class:"small muted"},org),h("p",null,desc),
        h("div",{class:"row end"},h("a",{class:"btn sm",href,target:"_blank",rel:"noopener noreferrer"},url?"Abrir sitio ↗":"Buscar en la web ↗"))));
    }
    info.textContent = n+" recursos"; if (!n) grid.append(h("div",{class:"empty"},"Sin resultados."));
  }
  render();
  v.append(h("p",{class:"small muted mt2"},"Los enlaces abren sitios externos (requieren conexión). Las universidades actualizan sus páginas cada semestre: verifica la edición vigente. Los recursos sin URL directa abren una búsqueda."));
}

/* =====================================================================
   VISTA: QUIZZES (por fase, por módulo, mixto y repaso espaciado)
   ===================================================================== */
function openQuiz(cfg){
  UI.quizCfg = cfg; UI.quiz = null;
  if (currentView()==="quizzes") route(); else location.hash = "quizzes";
}
function quizItems(cfg){
  const all = [...QBYID.values()];
  if (cfg.kind==="mixed") return shuffle(all).slice(0,10);
  if (cfg.kind==="srs") return shuffle(srsDue(S).map(id=>QBYID.get(id)).filter(Boolean)).slice(0,20);
  if (cfg.kind==="mods") return shuffle(all.filter(q=>cfg.mods.includes(q.mod)));
  return shuffle(all.filter(q=>q.ph===cfg.phase && (!cfg.mod || q.mod===cfg.mod)));
}
function quizLabel(cfg){
  if (cfg.kind==="mixed") return "Repaso mixto";
  if (cfg.kind==="srs") return "Repaso espaciado";
  if (cfg.kind==="mods") return cfg.label || "Quiz de la lección";
  const m = cfg.mod && M.find(x=>x.id===cfg.mod);
  return "Fase "+cfg.phase+(m ? " · "+m.title : "");
}
const modTitle = id => { const m = M.find(x=>x.id===id); return m ? m.title : ""; };
function viewQuiz(v){
  const cfg = UI.quizCfg || (UI.quizCfg = {kind:"phase", phase:1, mod:""});
  v.append(h("h1",{class:"page-title"},"Quizzes de recuerdo activo"),
    h("p",{class:"lead"},"Responde sin mirar apuntes: recordar es lo que fija el aprendizaje. Cada respuesta entra en tu repaso espaciado (1, 3, 7, 21 y 60 días) y verás la explicación de ingeniería. Meta: ≥ 80 % por fase."));
  const due = srsDue(S).length;
  v.append(h("div",{class:"grid g2"},
    h("div",{class:"card srs-card"+(due?" hot":"")},
      h("h3",null,"🔁 Repasos pendientes hoy ("+due+")"),
      h("p",{class:"small muted",style:"margin:0 0 10px"}, due ? "Preguntas cuyo intervalo venció. Repasarlas a tiempo es lo que convierte lo estudiado en memoria a largo plazo."
        : "Nada pendiente por hoy. Las preguntas que respondas volverán justo cuando estés a punto de olvidarlas."),
      h("button",{class:"btn primary sm",type:"button",disabled:!due,"aria-pressed":cfg.kind==="srs",onclick:()=>openQuiz({kind:"srs"})},due ? "Repasar ahora ("+Math.min(due,20)+")" : "Sin repasos hoy")),
    h("div",{class:"card"},
      h("h3",null,"🎲 Repaso mixto"),
      h("p",{class:"small muted",style:"margin:0 0 10px"},"10 preguntas al azar de todas las fases: la práctica intercalada mejora la retención frente a repasar un solo tema."),
      h("button",{class:"btn sm",type:"button","aria-pressed":cfg.kind==="mixed",onclick:()=>openQuiz({kind:"mixed"})},"Empezar repaso mixto"))));
  const tabs = h("div",{class:"row mt2",role:"group","aria-label":"Quiz por fase"});
  PH.forEach(p=>tabs.append(h("button",{class:"chip",type:"button","aria-pressed":cfg.kind==="phase" && cfg.phase===p.n,onclick:()=>openQuiz({kind:"phase",phase:p.n,mod:""})},
    "Fase "+p.n+(S.quiz[p.n] ? " · "+S.quiz[p.n].best+"/"+Q[p.n].length : ""))));
  v.append(tabs);
  if (cfg.kind==="phase"){
    const mods = M.filter(m=>m.p===cfg.phase);
    v.append(h("div",{class:"filters mt"},
      h("select",{"aria-label":"Filtrar por módulo",onchange:e=>openQuiz({kind:"phase",phase:cfg.phase,mod:e.target.value})},
        h("option",{value:""},"Toda la fase ("+Q[cfg.phase].length+" preguntas)"),
        mods.map(m=>{ const n = Q[cfg.phase].filter(q=>q.mod===m.id).length;
          return h("option",{value:m.id,selected:cfg.mod===m.id,disabled:!n},m.title+" ("+n+")"); }))));
  }
  const total = QBYID.size;
  v.append(h("div",{class:"small muted mt"},total+" preguntas en total · el orden de preguntas y opciones cambia en cada intento"));
  const box = h("div",{class:"card mt"}); v.append(box);
  if (!UI.quiz) UI.quiz = makeQuiz(cfg);
  draw();

  function makeQuiz(c){ return {cfg:c, items:quizItems(c).map(shuffleOptions), i:0, score:0, picked:null, done:false}; }
  function draw(){
    const z = UI.quiz; box.textContent="";
    if (!z.items.length){
      box.append(h("div",{class:"empty"}, z.cfg.kind==="srs" ? "🎉 No tienes repasos pendientes hoy. Vuelve mañana o practica con un quiz de fase." : "No hay preguntas para este filtro."));
      return;
    }
    if (z.done){
      const p = pct(z.score,z.items.length);
      box.append(h("h3",null,quizLabel(z.cfg)+" · resultado: "+z.score+"/"+z.items.length+" ("+p+"%)"), bar(p, p>=80?"ok":""),
        h("p",null,p>=80 ? "✅ Superaste el umbral de 80 %. Las preguntas acertadas se espaciarán más; sigue avanzando." :
          "Repasa las lecciones de lo que fallaste. Esas preguntas volverán mañana en tu repaso espaciado."),
        h("div",{class:"row"},h("button",{class:"btn primary",type:"button",onclick:()=>openQuiz(z.cfg)},"Reintentar"),
          z.cfg.kind==="phase" ? h("a",{class:"btn",href:"#malla",onclick:()=>{ Object.assign(UI.malla,{phase:z.cfg.phase,state:"all",cat:"all",q:""}); }},"Ir a los módulos de la fase") : null,
          srsDue(S).length ? h("button",{class:"btn",type:"button",onclick:()=>openQuiz({kind:"srs"})},"Ir a mis repasos ("+srsDue(S).length+")") : null));
      return;
    }
    const it = z.items[z.i];
    box.append(h("div",{class:"row spread small muted"},h("span",null,quizLabel(z.cfg)+" · Pregunta "+(z.i+1)+"/"+z.items.length),h("span",null,"Aciertos: "+z.score)),
      bar(pct(z.i,z.items.length)), h("div",{class:"small muted mt"},"Fase "+it.ph+" · "+modTitle(it.mod)), h("div",{class:"quiz-q"},it.q));
    it.o.forEach((txt,idx)=>{
      let cls = "opt";
      if (z.picked!==null){ if (idx===it.a) cls += " right"; else if (idx===z.picked) cls += " wrong"; }
      box.append(h("button",{class:cls,type:"button",disabled:z.picked!==null,onclick:()=>answer(idx)},h("span",{class:"k"},"ABCD"[idx]+")"),h("span",null,txt)));
    });
    if (z.picked!==null){
      const r = S.srs[it.id], days = r ? Math.round((parseDay(r.due)-parseDay(fmt(new Date())))/864e5) : 1;
      box.append(h("div",{class:"why",role:"status"},h("b",null,z.picked===it.a?"✔ Correcto. ":"✘ Incorrecto. "),it.w,
          h("div",{class:"small muted mt"},"🔁 Próximo repaso de esta pregunta: en "+days+(days===1?" día":" días")+".")),
        h("button",{class:"btn primary",type:"button",id:"nextQ",onclick:next},z.i+1===z.items.length?"Ver resultado":"Siguiente →"));
      const nb = $("#nextQ"); if (nb) nb.focus();
    }
  }
  function answer(idx){
    const z = UI.quiz, it = z.items[z.i]; if (z.picked!==null) return;
    z.picked = idx; const good = idx===it.a; if (good) z.score++;
    srsGrade(S, it.id, good);
    touchToday(); save(); draw();
  }
  function next(){
    const z = UI.quiz; z.i++; z.picked = null;
    if (z.i>=z.items.length){
      z.done = true;
      if (z.cfg.kind==="phase" && !z.cfg.mod){
        const prev = S.quiz[z.cfg.phase];
        S.quiz[z.cfg.phase] = {best:Math.max(z.score, prev?prev.best:0), last:z.score, attempts:(prev?prev.attempts:0)+1};
        save();
      }
      route(); return;
    }
    draw();
  }
}

/* =====================================================================
   VISTA: PROYECTOS
   ===================================================================== */
function validRepo(u){ return /^https:\/\/[^\s]+$/i.test(u) && u.length<=300; }
function viewProj(v){
  v.append(h("h1",{class:"page-title"},"Tracker de proyectos de portafolio"),
    h("p",{class:"lead"},"Los proyectos son tu evidencia profesional. Marca los requisitos, guarda el enlace de GitHub (https://…) y cambia el estado cuando esté publicado con README y tests."));
  const pd = projectsDone();
  v.append(h("div",{class:"card",style:"margin-bottom:14px"},h("div",{class:"row spread"},h("b",null,"Completados: "+pd+" / "+PR.length),h("span",{class:"small muted"},"Un proyecto cuenta como completado cuando su estado es «Completado»")),h("div",{class:"mt"},bar(pct(pd,PR.length),"ok"))));
  for (const p of PH){
    const ps = PR.filter(x=>x.p===p.n); if (!ps.length) continue;
    v.append(h("div",{class:"phase-h"},h("h2",null,"Fase "+p.n+" · "+p.name)));
    const g = h("div",{class:"grid g2"}); v.append(g);
    ps.forEach(pr=>g.append(projCard(pr)));
  }
  if (UI.projFocus){
    const el = v.querySelector('[data-id="'+UI.projFocus+'"]'); UI.projFocus = "";
    if (el) requestAnimationFrame(()=>{ el.scrollIntoView({block:"center"}); el.classList.add("pulse"); });
  }
}
function projCard(pr){
  const cardEl = h("div",{class:"card proj","data-id":pr.id});
  function draw(){
    const d = S.projects[pr.id] || {status:0,repo:"",checks:[]}; cardEl.textContent="";
    const mvpDone = pr.mvp.filter((_,i)=>d.checks.includes("m"+i)).length, advDone = pr.adv.filter((_,i)=>d.checks.includes("a"+i)).length;
    const sel = h("select",{class:"inp","aria-label":"Estado de "+pr.title,style:"width:auto",onchange:e=>{ d.status=Number(e.target.value); commit(d); }},
      PSTATE.map((l,i)=>h("option",{value:i,selected:d.status===i},l)));
    const repo = h("input",{class:"inp",type:"url",placeholder:"https://github.com/usuario/repositorio","aria-label":"Enlace del repositorio de "+pr.title,value:d.repo,maxlength:300,
      onchange:e=>{ const val = e.target.value.trim(); if (val && !validRepo(val)){ toast("El enlace debe empezar con https://"); e.target.value = d.repo; return; } d.repo = val; commit(d); }});
    const checks = (arr,pre)=>arr.map((t,i)=>h("label",{class:"chk"},h("input",{type:"checkbox",checked:d.checks.includes(pre+i),onchange:e=>{
      const k = pre+i; d.checks = d.checks.filter(c=>c!==k); if (e.target.checked) d.checks.push(k);
      if (d.status===0 && d.checks.length) d.status = 1; commit(d); }}),h("span",null,t)));
    cardEl.append(
      h("div",{class:"row spread"},h("span",{class:"badge acc"},"Fase "+pr.p),sel),
      h("h3",{style:"margin-top:8px"},pr.title),h("p",{class:"muted small",style:"margin:0"},pr.desc),
      h("h4",null,"MVP · "+mvpDone+"/"+pr.mvp.length),bar(pct(mvpDone,pr.mvp.length)),...checks(pr.mvp,"m"),
      h("h4",null,"Nivel avanzado · "+advDone+"/"+pr.adv.length),bar(pct(advDone,pr.adv.length)),...checks(pr.adv,"a"),
      h("h4",null,"Repositorio GitHub"),repo,
      d.repo && validRepo(d.repo) ? h("div",{class:"small mt"},h("a",{href:d.repo,target:"_blank",rel:"noopener noreferrer"},"Abrir repositorio ↗")) : null);
  }
  function commit(d){
    if (!d.status && !d.repo && !d.checks.length) delete S.projects[pr.id]; else S.projects[pr.id] = d;
    touchToday(); save(); draw();
    refreshProjHeader();
  }
  draw(); return cardEl;
}
function refreshProjHeader(){
  const first = $("#view > .card"); if (!first) return; const pd = projectsDone();
  first.textContent=""; first.append(h("div",{class:"row spread"},h("b",null,"Completados: "+pd+" / "+PR.length),h("span",{class:"small muted"},"Un proyecto cuenta como completado cuando su estado es «Completado»")),h("div",{class:"mt"},bar(pct(pd,PR.length),"ok")));
}

/* =====================================================================
   VISTA: CHEATSHEET
   ===================================================================== */
function viewCheat(v){
  v.append(h("h1",{class:"page-title"},"Cheatsheet copiable"),
    h("p",{class:"lead"},"Comandos esenciales con botón de copiar. Versión extendida en recursos/CHEATSHEET_COMANDOS.md."));
  const tabs = h("div",{class:"row"});
  const draw = () => { tabs.textContent=""; Object.keys(CHEAT).forEach(k=>tabs.append(h("button",{class:"chip",type:"button","aria-pressed":UI.cheat===k,onclick:()=>{ UI.cheat=k; draw(); render(); }},k))); };
  draw();
  const q = h("input",{type:"search",class:"inp",placeholder:"Filtrar comandos…","aria-label":"Filtrar comandos",value:UI.cheatQ,style:"width:100%;max-width:340px",oninput:e=>{ UI.cheatQ=e.target.value; render(); }});
  const list = h("div",{class:"grid g2 mt"});
  v.append(tabs,h("div",{class:"mt"},q),list);
  function render(){
    list.textContent=""; const term = UI.cheatQ.trim().toLowerCase();
    const items = CHEAT[UI.cheat].filter(([t,c])=>!term || (t+" "+c).toLowerCase().includes(term));
    items.forEach(([title,cmd])=>{
      const code = h("code",null,cmd);
      const b = h("button",{class:"btn sm",type:"button",onclick:async()=>{
        const ok = await copyText(cmd);
        if (!ok){ const r = document.createRange(); r.selectNodeContents(code); const sel = getSelection(); sel.removeAllRanges(); sel.addRange(r); }
        b.textContent = ok?"✔ Copiado":"Seleccionado: pulsa Ctrl+C"; setTimeout(()=>b.textContent="Copiar",2200); }},"Copiar");
      list.append(h("div",{class:"card"},h("div",{class:"row spread"},h("b",{class:"small"},title),b),h("pre",{class:"cmd"},code)));
    });
    if (!items.length) list.append(h("div",{class:"empty"},"Sin coincidencias."));
  }
  render();
}

/* =====================================================================
   VISTA: CUADERNO TÉCNICO (Editar / Vista previa / Dividido)
   ===================================================================== */
function viewNotes(v){
  v.append(h("h1",{class:"page-title"},"Cuaderno técnico"),
    h("p",{class:"lead"},"Un bloc por fase en Markdown. Escribe con tus propias palabras (técnica Feynman): qué aprendiste, errores y su causa raíz, preguntas pendientes. Usa la vista previa para ver el formato."));
  const tabs = h("div",{class:"row"}); const status = h("span",{class:"small muted"});
  const ta = h("textarea",{class:"inp",placeholder:"# Notas de la fase\n\n- Concepto clave:\n- Error que cometí y su causa raíz:\n- Pregunta pendiente:\n\n```python\n# un ejemplo que quiero recordar\n```",spellcheck:"false","aria-label":"Notas de la fase"});
  const prev = h("article",{class:"md note-preview","aria-label":"Vista previa de las notas","aria-live":"off"});
  const wrap = h("div",{class:"note-wrap"},ta,prev);
  const modeBar = h("div",{class:"seg-ctl",role:"group","aria-label":"Modo del cuaderno"});
  const wide = () => !window.matchMedia || matchMedia("(min-width: 1000px)").matches;
  let timer = null, pvTimer = null;
  const info = () => { const n = (S.notes[UI.notePhase]||"").length; status.textContent = n+" caracteres"; };
  const drawTabs = () => { tabs.textContent=""; PH.forEach(p=>tabs.append(h("button",{class:"chip",type:"button","aria-pressed":UI.notePhase===p.n,onclick:()=>{ flush(); UI.notePhase=p.n; drawTabs(); ta.value = S.notes[p.n]||""; info(); renderPreview(); }},"Fase "+p.n+(S.notes[p.n]?" ●":"")))); };
  function flush(){ clearTimeout(timer); timer = null; const val = ta.value; if (val) S.notes[UI.notePhase]=val.slice(0,300000); else delete S.notes[UI.notePhase]; touchToday(); save(); }
  function renderPreview(){
    if (UI.noteMode==="edit") return;
    prev.textContent = "";
    if (!ta.value.trim()){ prev.append(h("p",{class:"muted"},"Nada que mostrar todavía. Escribe en Markdown: # títulos, - listas, **negrita**, `código` y bloques ```.")); return; }
    prev.append(mdToFragment(ta.value, "cuaderno.md"));   // construcción segura: nunca innerHTML con tus notas
  }
  function drawModes(){
    modeBar.textContent = "";
    [["edit","✎ Editar"],["preview","👁 Vista previa"],["split","◫ Dividido"]].forEach(([k,l])=>{
      if (k==="split" && !wide()) return;
      modeBar.append(h("button",{type:"button","aria-pressed":UI.noteMode===k,onclick:()=>setMode(k)},l));
    });
  }
  function setMode(m){
    if (m==="split" && !wide()) m = "edit";
    UI.noteMode = m; wrap.className = "note-wrap mode-"+m; drawModes(); renderPreview();
    if (m!=="preview") ta.focus({preventScroll:true});
  }
  ta.value = S.notes[UI.notePhase]||""; drawTabs(); info();
  ta.addEventListener("input",()=>{
    status.textContent="Guardando…"; clearTimeout(timer);
    timer = setTimeout(()=>{ flush(); drawTabs(); info(); status.textContent += " · guardado "+new Date().toLocaleTimeString(); },500);
    if (UI.noteMode!=="edit"){ clearTimeout(pvTimer); pvTimer = setTimeout(renderPreview, 250); }
  });
  prev.addEventListener("click", async e=>{
    const b = e.target.closest(".copy"); if (!b) return;
    const ok = await copyText(b.closest(".codeblock").querySelector("pre").textContent);
    b.textContent = ok ? "✓ Copiado" : "No se pudo"; setTimeout(()=>{ b.textContent = "Copiar"; }, 1600);
  });
  const flushPending = () => { if (timer) flush(); };
  const onVisibility = () => { if (document.visibilityState==="hidden") flushPending(); };
  document.addEventListener("academia:flush", flushPending);
  const onResize = () => { if (UI.noteMode==="split" && !wide()) setMode("edit"); else drawModes(); };
  window.addEventListener("beforeunload", flushPending);
  document.addEventListener("visibilitychange", onVisibility);
  window.addEventListener("resize", onResize);
  onLeave(()=>{ flushPending(); clearTimeout(pvTimer);
    window.removeEventListener("beforeunload", flushPending); document.removeEventListener("academia:flush", flushPending); document.removeEventListener("visibilitychange", onVisibility); window.removeEventListener("resize", onResize); });
  const md = n => "# Cuaderno Técnico — Fase "+n+": "+PH[n-1].name+"\n\n"+(S.notes[n]||"_(sin notas)_")+"\n";
  v.append(h("div",{class:"row spread"},tabs,modeBar),h("div",{class:"mt"},wrap),
    h("div",{class:"row spread mt"},status,h("div",{class:"row"},
      h("button",{class:"btn",type:"button",onclick:()=>{ flush(); download("cuaderno_fase_"+UI.notePhase+".md",md(UI.notePhase),"text/markdown"); toast("Exportado ✔"); }},"Exportar esta fase (.md)"),
      h("button",{class:"btn primary",type:"button",onclick:()=>{ flush(); download("cuaderno_tecnico_completo.md",PH.map(p=>md(p.n)).join("\n---\n\n"),"text/markdown"); toast("Exportado ✔"); }},"Exportar todo (.md)"))));
  setMode(UI.noteMode || "edit");
}

/* =====================================================================
   VISTA: LECCIONES (lector de Markdown sin dependencias)
   ===================================================================== */
const mdCache = new Map();
async function fetchDoc(path){
  if (mdCache.has(path)) return mdCache.get(path);
  const r = await fetch(path);
  if (!r.ok) throw new Error("HTTP "+r.status);
  const t = await r.text(); mdCache.set(path,t); return t;
}
const cleanTitle = t => t.replace(/^(Módulo|Fase)\s*\d+\s*[—–:-]\s*/,"");
function readCount(path, secs){ return (S.reads[path]||[]).filter(id=>secs.includes(id)).length; }
function lessonsParse(){
  const rest = location.hash.slice("#lecciones".length);
  if (!rest.startsWith("/")) return {path:"",anchor:""};
  let s = rest.slice(1); try { s = decodeURIComponent(s); } catch(e){}
  const [path, anchor] = s.split("~");
  return {path: MD_PATH_RE.test(path) && !path.includes("..") ? path : "", anchor: anchor||""};
}
function lessonName(d){ return d.phase ? "Fase "+d.phase+" · "+d.label : d.label; }

/* --- barra de lectura (un único listener global) --- */
let readbarHooked = false;
function hookReadbar(){
  if (readbarHooked) return; readbarHooked = true;
  const upd = () => {
    const bar = document.querySelector(".readbar>i"), art = document.querySelector("article.md");
    if (!bar || !art) return;
    const top = art.getBoundingClientRect().top + window.scrollY, span = art.offsetHeight - window.innerHeight;
    const p = span > 0 ? Math.min(1, Math.max(0, (window.scrollY - top + 80) / span)) : 1;
    bar.style.width = (p*100).toFixed(1)+"%";
  };
  window.addEventListener("scroll", upd, {passive:true}); window.addEventListener("resize", upd);
}

/* --- vista de una lección --- */
let lessonObs = [];
function viewLecciones(v){
  onLeave(()=>{ lessonObs.forEach(o=>o.disconnect()); lessonObs = []; });
  const {path, anchor} = lessonsParse();
  if (!path) return lessonsIndex(v);
  const idx = DOCS.findIndex(d=>d.path===path), doc = DOCS[idx];
  if (idx>=0 && S.last!==path){ S.last = path; save(); }
  const art = h("article",{class:"md"},h("p",{class:"muted"},"Cargando lección…"));
  const side = h("aside",{class:"toc-wrap"});
  v.append(h("div",{class:"readbar","aria-hidden":"true"},h("i")),
    h("div",{class:"row spread lesson-top"},h("a",{class:"btn sm",href:"#lecciones"},"← Todas las lecciones"),
      h("a",{class:"small muted",href:REPO+"/blob/main/"+path,target:"_blank",rel:"noopener"},"Ver en GitHub ↗")),
    h("div",{class:"lesson"},art,side));
  hookReadbar();
  fetchDoc(path).then(text=>{
    art.innerHTML = mdToHtml(text, path);
    renderLesson(art, side, v, path, doc, idx, anchor);
  }).catch(()=>{
    art.textContent = "";
    art.append(h("div",{class:"warnbox"},"No se pudo cargar la lección. Este lector necesita abrirse desde un servidor web (la dirección de Vercel o un servidor local); no funciona abriendo index.html con doble clic. Mientras tanto puedes leerla en GitHub: ",
      h("a",{href:REPO+"/blob/main/"+path,target:"_blank",rel:"noopener"},path)));
  });
}
function buildHero(art, doc, path, secs){
  const h1 = art.querySelector("h1");
  const words = art.textContent.split(/\s+/).filter(Boolean).length, min = Math.max(1, Math.round(words/200));
  const codes = art.querySelectorAll(".codeblock").length, nw = (WIDGETS[path]||[]).length;
  const kicker = doc ? (doc.phase ? "Fase "+doc.phase+" · "+doc.label : "Guía general") : "Documento";
  const title = h("h1");
  if (h1){ title.innerHTML = h1.innerHTML; title.innerHTML = cleanTitle(title.innerHTML); } else title.textContent = doc ? doc.label : path;
  const ring = h("div",{class:"ring"});
  ring.innerHTML = '<svg viewBox="0 0 36 36" aria-hidden="true"><circle cx="18" cy="18" r="15.9" class="r-bg"/><circle cx="18" cy="18" r="15.9" class="r-fg" stroke-dasharray="0 100"/></svg><b>0%</b>';
  const intro = h("div",{class:"intro"});
  if (h1){ let nx = h1.nextElementSibling, k = 0;
    while (nx && k<4 && /^(P|BLOCKQUOTE)$/.test(nx.tagName)){ const after = nx.nextElementSibling; intro.append(nx); nx = after; k++; } }
  const hero = h("header",{class:"lesson-hero"},
    h("div",{class:"hero-main"},h("div",{class:"kicker"},kicker),title,
      h("div",{class:"chips"},h("span",{class:"chip2"},"⏱ ~"+min+" min de lectura"),
        secs.length ? h("span",{class:"chip2"},"§ "+secs.length+" secciones") : null,
        codes ? h("span",{class:"chip2"},"💻 "+codes+" bloques de código") : null,
        (VIDEOS[path]||[]).length ? h("span",{class:"chip2"},"🎬 "+VIDEOS[path].length+" videos") : null,
        nw ? h("span",{class:"chip2 hot"},"🧪 "+nw+" ejercicios interactivos") : null)),
    secs.length ? ring : null);
  if (h1) h1.replaceWith(hero); else art.prepend(hero);
  if (intro.childNodes.length) hero.after(intro);
  hero.setProgress = (a,b) => {
    const p = pct(a,b); ring.querySelector(".r-fg").setAttribute("stroke-dasharray", p+" 100");
    ring.querySelector("b").textContent = p+"%"; ring.classList.toggle("ok", b>0 && a===b); ring.title = a+" de "+b+" secciones leídas";
  };
  return hero;
}
const CALLOUT = [
  ["warn","⚠️",/^(⚠|error|errores|trampa|cuidado|advertencia|peligro|ojo|overflow|señales|nunca|riesgo|antipatr|no hagas)/i],
  ["tip","💡",/^(regla|clave|idea|consejo|tip|cómo aplicar|ventaja|uso real|importante|recuerda|truco|buena práctica|criterio|lo que te enseña)/i],
  ["info","ℹ️",/^(nota|alcance|prueba de fuego|contexto|definición|por qué|resumen|objetivo|meta)/i]
];
function calloutOf(text){
  const t = text.trim();
  if (t.startsWith("⚠")) return ["warn","⚠️"];
  const s = t.replace(/^[^\p{L}]+/u,"");
  for (const [k,ic,re] of CALLOUT) if (re.test(s)) return [k,ic];
  return null;
}
function enhanceCallouts(art){
  art.querySelectorAll("blockquote").forEach(bq=>{
    if (bq.parentElement.closest("blockquote")) return;
    const c = calloutOf(bq.textContent) || ["info","💬"]; bq.classList.add("callout",c[0]); bq.setAttribute("data-ic",c[1]);
  });
  art.querySelectorAll("p").forEach(p=>{
    if (p.closest("blockquote,li,td,.lesson-hero")) return;
    const s = p.firstChild; if (!s || s.nodeType!==1 || s.tagName!=="STRONG") return;
    const c = calloutOf(s.textContent); if (c){ p.classList.add("callout",c[0]); p.setAttribute("data-ic",c[1]); }
  });
}
function renderLesson(art, side, v, path, doc, idx, anchor){
  const secs = [...art.querySelectorAll("h2")];
  const hero = buildHero(art, doc, path, secs);
  enhanceCallouts(art);
  const vs = videoSection(path);
  if (vs){ const firstH2 = art.querySelector("h2"); if (firstH2) firstH2.before(vs); else art.append(vs); }
  (WIDGETS[path]||[]).forEach(([pre,make])=>{ try{ placeWidget(art, pre, make); }catch(e){ console.error("widget", pre, e); } });

  const ids = secs.map(s=>s.id), reads = new Set((S.reads[path]||[]).filter(id=>ids.includes(id)));
  const toc = secs.map(s=>[s.id, h("li",null,h("a",{href:"#","data-anchor":s.id},s.textContent))]);
  const btns = new Map();
  secs.forEach(s=>{ const b = h("button",{type:"button",class:"sec-check",onclick:()=>toggle(s.id)}); btns.set(s.id,b); s.append(b); });
  const tocBar = h("i"), tocCount = h("small",{class:"muted"});
  if (secs.length){
    const det = h("details",{class:"toc",open:true},h("summary",null,"En esta lección"),
      h("div",{class:"toc-prog"},h("div",{class:"bar"},tocBar),tocCount), h("ol",null,toc.map(x=>x[1])));
    if (window.matchMedia && matchMedia("(max-width: 1279px)").matches) det.open = false;
    side.append(det);
  }
  const mods = LESSON_MODS[path]||[], doneBox = h("div",{class:"done-box",role:"status"}); doneBox.hidden = true;
  if (doc && doc.phase) art.append(practiceBox(doc, path, mods));
  art.append(doneBox);
  function drawDone(){
    const full = secs.length>0 && reads.size===secs.length;
    doneBox.textContent = ""; doneBox.hidden = !(full && mods.length);
    if (doneBox.hidden) return;
    doneBox.append(h("b",null,"🎉 Completaste todas las secciones de esta lección"),
      h("p",{class:"small muted"},"Marca en la Malla el módulo que cubre. Hazlo cuando también hayas terminado su práctica (regla 70/30)."),
      h("div",{class:"row"}, mods.map(id=>{ const m = M.find(x=>x.id===id);
        return S.modules[id]===2 ? h("span",{class:"badge ok"},"✔ "+m.title+" · completado")
          : h("button",{class:"btn sm primary",type:"button",onclick:()=>{ S.modules[id] = 2; touchToday(); save(); toast("Módulo completado en la Malla ✔"); drawDone(); }},"✓ Completar módulo: "+m.title); }),
        h("a",{class:"btn sm",href:"#malla",onclick:()=>{ Object.assign(UI.malla,{phase:doc?doc.phase:0,state:"all",cat:"all",q:"",focus:mods[0]}); }},"Ver en la Malla →")));
  }
  function refresh(){
    drawDone();
    for (const [id,b] of btns){ const on = reads.has(id); b.textContent = on ? "✓ Leída" : "Marcar como leída"; b.classList.toggle("on",on); b.setAttribute("aria-pressed",String(on)); }
    toc.forEach(([id,li])=>li.classList.toggle("read", reads.has(id)));
    tocBar.style.width = pct(reads.size, secs.length)+"%"; tocCount.textContent = reads.size+" de "+secs.length+" secciones leídas";
    hero.setProgress(reads.size, secs.length);
  }
  function toggle(id){
    const was = reads.size===secs.length;
    if (reads.has(id)) reads.delete(id); else reads.add(id);
    if (reads.size) S.reads[path] = [...reads]; else delete S.reads[path];
    touchToday(); save(); refresh();
    if (!was && reads.size===secs.length) toast("🎉 ¡Lección completada! Al final de la lección puedes completar su módulo en la Malla.");
  }
  refresh();

  const jump = e => {
    const a = e.target.closest("a[data-anchor]"); if (!a) return;
    e.preventDefault(); const el = document.getElementById(a.getAttribute("data-anchor")); if (el) el.scrollIntoView({behavior:"smooth",block:"start"});
  };
  art.addEventListener("click", jump); side.addEventListener("click", jump);
  art.addEventListener("click", async e=>{
    const b = e.target.closest(".copy"); if (!b) return;
    const ok = await copyText(b.closest(".codeblock").querySelector("pre").textContent);
    b.textContent = ok ? "✓ Copiado" : "No se pudo"; setTimeout(()=>{ b.textContent = "Copiar"; }, 1600);
  });

  if ("IntersectionObserver" in window){
    const spy = new IntersectionObserver(es=>es.forEach(en=>{
      if (en.isIntersecting) toc.forEach(([id,li])=>li.classList.toggle("active", id===en.target.id));
    }),{rootMargin:"0px 0px -75% 0px"});
    secs.forEach(s=>spy.observe(s)); lessonObs.push(spy);
    const rv = new IntersectionObserver(es=>es.forEach(en=>{ if (en.isIntersecting){ en.target.classList.add("in"); rv.unobserve(en.target); } }),{rootMargin:"0px 0px -6% 0px"});
    art.querySelectorAll(".codeblock,.tblwrap,.callout,.widget").forEach(el=>{ el.classList.add("rv"); rv.observe(el); });
    lessonObs.push(rv);
  }

  const navCard = (d,dir) => h("a",{class:"lnav "+dir,href:"#lecciones/"+d.path},h("small",null,dir==="prev"?"← Anterior":"Siguiente →"),h("b",null,lessonName(d)));
  v.append(h("div",{class:"lnav-row"}, idx>0 ? navCard(DOCS[idx-1],"prev") : h("span"),
    idx>=0 && idx<DOCS.length-1 ? navCard(DOCS[idx+1],"next") : h("span")));
  const target = anchor ? document.getElementById(anchor) : null;
  if (target) target.scrollIntoView(); else window.scrollTo(0,0);
}

function practiceBox(doc, path, mods){
  const qs = [...QBYID.values()].filter(q=>mods.includes(q.mod));
  return h("section",{class:"widget practice"},
    h("div",{class:"w-h"},h("span",{class:"w-tag"},"🛠 Practica"),h("b",null,"Comprueba lo aprendido")),
    h("p",{class:"w-sub"},"1) Ejecuta los laboratorios de la Fase "+doc.phase+" en la terminal de VS Code (PowerShell o Git Bash), desde la carpeta del proyecto:"),
    cmdBox(verifyCmd(doc.phase)),
    h("p",{class:"w-sub"},"2) Responde el quiz sin mirar la lección. Lo que falles volverá en tu repaso espaciado."),
    h("div",{class:"row"},
      qs.length ? h("button",{class:"btn primary sm",type:"button",onclick:()=>openQuiz({kind:"mods",mods,label:"Quiz · "+lessonName(doc)})},"🧠 Quiz de esta lección ("+qs.length+")") : null,
      h("button",{class:"btn sm",type:"button",onclick:()=>openQuiz({kind:"phase",phase:doc.phase,mod:""})},"Quiz completo de la Fase "+doc.phase+" ("+Q[doc.phase].length+")")));
}

/* --- índice de lecciones --- */
function lessonsIndex(v){
  const lastDoc = DOCS.find(d=>d.path===S.last), first = DOCS[0];
  v.append(h("div",{class:"lib-hero"},
    h("div",null,h("h1",{class:"page-title"},"📖 Lecciones"),
      h("p",{class:"lead"},"Lee cada guía y módulo con formato, ejemplos de código resaltados y ejercicios interactivos. Marca cada sección cuando la termines: tu avance se guarda en este navegador y en el respaldo JSON.")),
    lastDoc ? h("a",{class:"btn",href:"#lecciones/"+lastDoc.path},"▶ Continuar: "+lessonName(lastDoc))
            : h("a",{class:"btn",href:"#lecciones/"+first.path},"▶ Empezar por la guía de estudio")));
  const tiles = [];
  const group = (num, name, docs, badge) => {
    const grid = h("div",{class:"ltiles"});
    for (const d of docs){
      const title = h("span",{class:"lt-title"},d.label), barI = h("i"), meta = h("small",{class:"muted"},"…");
      const ic = d.phase ? (d.label.startsWith("Módulo") ? d.label.slice(-1) : "★") : "📄";
      const a = h("a",{class:"ltile",href:"#lecciones/"+d.path},h("span",{class:"lt-ic"},ic),
        h("span",{class:"lt-body"},h("small",{class:"lt-kick"},d.phase ? d.label : "Guía"),title,h("span",{class:"lt-bar"},barI),meta));
      tiles.push({d,title,barI,meta,a}); grid.append(a);
    }
    return h("section",{class:"lgroup"},h("div",{class:"lg-h"},h("span",{class:"lg-num"},num),
      h("div",null,h("h2",null,name), badge ? h("small",{class:"muted"},badge) : null)), grid);
  };
  v.append(group("★","Empieza aquí: guías generales", DOCS.filter(d=>!d.phase)));
  for (const p of PH) v.append(group(String(p.n),"Fase "+p.n+" · "+p.name, DOCS.filter(d=>d.phase===p.n), p.months));
  for (const t of tiles){
    const d = t.d, secs = d.secs||[], done = readCount(d.path, secs), tot = secs.length;
    if (d.phase && d.title) t.title.textContent = cleanTitle(d.title);
    t.barI.style.width = pct(done,tot)+"%";
    t.meta.textContent = tot && done===tot ? "✓ Completada · ~"+d.min+" min" : done+"/"+tot+" secciones · ~"+d.min+" min";
    t.a.classList.toggle("done", tot>0 && done===tot);
  }
}

function videoSection(path){
  const list = VIDEOS[path]||[], q = VIDEO_Q[path];
  if (!list.length && !q) return null;
  const grid = h("div",{class:"vgrid"});
  for (const [id,title,ch,lang] of list){
    const frame = h("div",{class:"vframe"});
    const thumb = h("button",{type:"button",class:"vthumb","aria-label":"Reproducir: "+title,onclick:()=>{
      frame.textContent = "";
      frame.append(h("iframe",{src:"https://www.youtube-nocookie.com/embed/"+id+"?autoplay=1&rel=0",title,
        allow:"accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture",allowfullscreen:true,referrerpolicy:"strict-origin-when-cross-origin"}));
    }},h("img",{src:"https://i.ytimg.com/vi/"+id+"/hqdefault.jpg",alt:"",loading:"lazy"}),h("span",{class:"vplay","aria-hidden":"true"},"▶"),
      h("span",{class:"vlang"},lang==="es"?"ES":"EN"));
    frame.append(thumb);
    grid.append(h("div",{class:"vcard"+(grid.children.length>=4?" vmore":"")},frame,h("div",{class:"vmeta"},h("b",null,title),
      h("small",{class:"muted"},ch+" · "+(lang==="es"?"Español":"Inglés (puedes activar subtítulos en español)")),
      h("a",{class:"small",href:"https://www.youtube.com/watch?v="+id,target:"_blank",rel:"noopener"},"Abrir en YouTube ↗"))));
  }
  return h("section",{class:"videos"},
    h("div",{class:"w-h"},h("span",{class:"w-tag vtag"},"🎬 Videos"),h("b",null,"Videos recomendados")),
    h("p",{class:"w-sub"},list.length ? "Míralos antes o después de leer. Recuerda la regla 70/30: después del video, practica con el laboratorio."
      : "Todavía no hay videos verificados para esta lección. Usa la búsqueda preparada:"),
    list.length ? grid : null,
    list.length>4 ? h("button",{type:"button",class:"btn sm vtoggle",onclick:e=>{ const open = grid.classList.toggle("all");
      e.currentTarget.textContent = open ? "Mostrar menos" : "▼ Ver "+(list.length-4)+(list.length-4===1?" video más":" videos más"); }},"▼ Ver "+(list.length-4)+(list.length-4===1?" video más":" videos más")) : null,
    q ? h("div",{class:"w-row"},h("a",{class:"btn sm",href:"https://www.youtube.com/results?search_query="+encodeURIComponent(q),target:"_blank",rel:"noopener"},"🔎 Buscar más en YouTube")) : null);
}
/* =====================================================================
   POMODORO (barra lateral): 50/10 o 25/5, Práctica o Teoría
   ===================================================================== */
const POMO_PRESETS = {"50":[50,10], "25":[25,5]};
const POMO = {phase:"focus", running:false, endAt:0, remain:0, tick:null, title:document.title};
const pomoLen = phase => POMO_PRESETS[S.pomo.preset][phase==="focus" ? 0 : 1] * 60;
const mmss = s => pad(Math.floor(s/60))+":"+pad(s%60);
function buildPomo(){
  const el = $("#pomo"); if (!el) return; el.textContent = "";
  const time = h("div",{class:"pomo-time"}), ph = h("small",{class:"pomo-ph"});
  const startBtn = h("button",{class:"btn sm primary",type:"button",onclick:()=>POMO.running ? pause() : start()});
  const preset = h("select",{class:"inp","aria-label":"Duración del pomodoro",onchange:e=>{ S.pomo.preset = e.target.value; save(); if (!POMO.running) reset(); }},
    h("option",{value:"50",selected:S.pomo.preset==="50"},"50 / 10 min"), h("option",{value:"25",selected:S.pomo.preset==="25"},"25 / 5 min"));
  const cats = h("div",{class:"seg-ctl sm",role:"group","aria-label":"Actividad que registras"});
  const drawCats = () => { cats.textContent = ""; [["p","Práctica"],["t","Teoría"]].forEach(([k,l])=>cats.append(
    h("button",{type:"button","aria-pressed":S.pomo.cat===k,onclick:()=>{ S.pomo.cat = k; save(); drawCats(); }},l))); };
  el.append(h("div",{class:"row spread"},h("b",{class:"small"},"⏱ Pomodoro"),preset), cats,
    h("div",{class:"pomo-clock"},time,ph), h("div",{class:"row"},startBtn,h("button",{class:"btn sm",type:"button",onclick:reset},"↺ Reiniciar")));
  function draw(){
    const r = POMO.running ? Math.max(0, Math.round((POMO.endAt-Date.now())/1000)) : POMO.remain;
    time.textContent = mmss(r);
    ph.textContent = POMO.phase==="focus" ? "Enfoque · "+(S.pomo.cat==="p"?"Práctica":"Teoría") : "Descanso ☕";
    startBtn.textContent = POMO.running ? "⏸ Pausar" : (r < pomoLen(POMO.phase) ? "▶ Continuar" : "▶ Iniciar");
    el.classList.toggle("running", POMO.running); el.classList.toggle("brk", POMO.phase!=="focus");
    document.title = POMO.running ? mmss(r)+" · "+(POMO.phase==="focus"?"Enfoque":"Descanso")+" · Academia" : POMO.title;
    if (POMO.running && r<=0) finish();
  }
  function start(){ POMO.endAt = Date.now() + POMO.remain*1000; POMO.running = true; clearInterval(POMO.tick); POMO.tick = setInterval(draw, 1000); draw(); }
  function pause(){ POMO.remain = Math.max(0, Math.round((POMO.endAt-Date.now())/1000)); POMO.running = false; clearInterval(POMO.tick); draw(); }
  function reset(){ clearInterval(POMO.tick); POMO.running = false; POMO.phase = "focus"; POMO.remain = pomoLen("focus"); draw(); }
  function finish(){
    clearInterval(POMO.tick); POMO.running = false;
    if (POMO.phase==="focus"){
      const mins = POMO_PRESETS[S.pomo.preset][0], cat = S.pomo.cat;
      logMinutes(cat, mins);
      toast("🍅 ¡Pomodoro completado! "+mins+" min de "+(cat==="p"?"Práctica":"Teoría")+" registrados. Descanso de "+POMO_PRESETS[S.pomo.preset][1]+" min.");
      POMO.phase = "break"; POMO.remain = pomoLen("break"); start();
      if (currentView()==="panel") route();
    } else {
      toast("☕ Descanso terminado. Inicia otro pomodoro cuando quieras.");
      POMO.phase = "focus"; POMO.remain = pomoLen("focus"); draw();
    }
  }
  drawCats();
  if (!POMO.running && !POMO.remain) POMO.remain = pomoLen("focus");
  draw();
  document.addEventListener("visibilitychange", ()=>{ if (POMO.running) draw(); });
}

/* =====================================================================
   BÚSQUEDA GLOBAL (Ctrl+K / Cmd+K)
   ===================================================================== */
const norm = s => String(s).normalize("NFD").replace(/\p{M}/gu,"").toLowerCase();
let SEARCH_IDX = null;
function searchIndex(){
  if (SEARCH_IDX) return SEARCH_IDX;
  const idx = [], add = (kind, ico, title, sub, go, extra="") => idx.push({kind, ico, title, sub, go, text:norm(title+" "+sub+" "+extra)});
  const goHash = hash => () => { if (location.hash==="#"+hash) route(); else location.hash = hash; };
  for (const m of M) add("Módulo","☰",m.title,"Fase "+m.p+" · "+m.cat,
    ()=>{ Object.assign(UI.malla,{phase:m.p,state:"all",cat:"all",q:"",focus:m.id}); goHash("malla")(); }, m.desc+" "+m.topics.join(" "));
  for (const d of DOCS){
    const t = d.phase && d.title ? cleanTitle(d.title) : d.label;
    add("Lección","📖",t,lessonName(d),goHash("lecciones/"+d.path));
    (d.heads||[]).forEach((hd,k)=>add("Sección","§",hd.replace(/^\d+(\.\d+)*\.?\s*/,""),t,goHash("lecciones/"+d.path+"~"+d.secs[k])));
  }
  for (const [tab, list] of Object.entries(CHEAT)) for (const [t,cmd] of list)
    add("Comando",">_",cmd,"Cheatsheet "+tab+" · "+t,()=>{ UI.cheat = tab; UI.cheatQ = cmd.slice(0,60); goHash("cheatsheet")(); }, t);
  for (const p of PR) add("Proyecto","◆",p.title,"Fase "+p.p+" · proyecto de portafolio",()=>{ UI.projFocus = p.id; goHash("proyectos")(); }, p.desc);
  if (typeof GLOSSARY!=="undefined") for (const [term,def,anchor] of GLOSSARY)
    add("Glosario","📚",term,def,goHash("lecciones/recursos/GLOSARIO_CS_INGENIERIA.md~"+anchor));
  return SEARCH_IDX = idx;
}
const KIND_RANK = {"Módulo":0,"Lección":1,"Glosario":2,"Proyecto":3,"Comando":4,"Sección":5};
function searchFind(q, limit=40){
  const terms = norm(q).split(/\s+/).filter(Boolean); if (!terms.length) return [];
  const out = [];
  for (const it of searchIndex()){
    if (!terms.every(t=>it.text.includes(t))) continue;
    const tl = norm(it.title); let score = KIND_RANK[it.kind];
    if (tl.startsWith(terms[0])) score -= 6; else if (tl.includes(terms[0])) score -= 3;
    if (terms.length>1 && terms.every(t=>tl.includes(t))) score -= 4;
    out.push([score, it]);
  }
  return out.sort((a,b)=>a[0]-b[0]).slice(0,limit).map(x=>x[1]);
}
function markText(el, text, q){
  const terms = norm(q).split(/\s+/).filter(Boolean), n = norm(text);
  // las posiciones coinciden porque norm() solo quita marcas diacríticas combinadas de texto ya compuesto
  if (n.length!==text.length || !terms.length){ el.append(text); return; }
  let i = 0; const hits = [];
  for (const t of terms){ let k = n.indexOf(t); while (k>=0){ hits.push([k,k+t.length]); k = n.indexOf(t,k+t.length); } }
  hits.sort((a,b)=>a[0]-b[0]);
  for (const [a,b] of hits){ if (a<i) continue; el.append(text.slice(i,a), h("mark",null,text.slice(a,b))); i = b; }
  el.append(text.slice(i));
}
function openSearch(){
  const dlg = $("#searchDlg"); if (!dlg || dlg.open) return;
  closeDrawer(false);
  dlg.textContent = "";
  let results = [], sel = 0;
  const input = h("input",{type:"search",class:"search-in",placeholder:"Busca módulos, lecciones, comandos, proyectos o términos…",autocomplete:"off",spellcheck:"false",
    role:"combobox","aria-expanded":"true","aria-controls":"searchList","aria-autocomplete":"list","aria-label":"Buscar"});
  const list = h("ul",{class:"search-list",id:"searchList",role:"listbox","aria-label":"Resultados"});
  const hint = h("div",{class:"search-hint small muted"},h("span",null,h("kbd",null,"↑"),h("kbd",null,"↓")," navegar  ",h("kbd",null,"Enter")," abrir  ",h("kbd",null,"Esc")," cerrar"),h("span",{id:"searchCount"}));
  dlg.append(h("div",{class:"search-box"},input,h("button",{class:"icon-btn",type:"button","aria-label":"Cerrar búsqueda",onclick:()=>dlg.close()},"✕")), list, hint);
  function draw(){
    list.textContent = "";
    const q = input.value.trim();
    results = q ? searchFind(q) : [];
    $("#searchCount").textContent = q ? results.length+(results.length===40?"+":"")+" resultados" : "";
    if (!q){
      list.append(h("li",{class:"search-empty"},"Prueba con «deadlock», «git revert», «JOIN», «Raft» o «Big O»."));
      input.removeAttribute("aria-activedescendant"); return;
    }
    if (!results.length){ list.append(h("li",{class:"search-empty"},"Sin resultados para «"+q+"».")); input.removeAttribute("aria-activedescendant"); return; }
    sel = Math.min(sel, results.length-1);
    results.forEach((r,k)=>{
      const t = h("b"); markText(t, r.title, q);
      list.append(h("li",{id:"sr"+k,role:"option","aria-selected":k===sel,class:"search-item",onclick:()=>pick(k),onmousemove:()=>{ if (sel!==k){ sel = k; mark(); } }},
        h("span",{class:"si-ico","aria-hidden":"true"},r.ico), h("span",{class:"si-body"},t,h("small",{class:"muted"},r.sub)), h("span",{class:"si-kind"},r.kind)));
    });
    mark();
  }
  function mark(){
    [...list.children].forEach((li,k)=>li.setAttribute("aria-selected", String(k===sel)));
    const cur = list.children[sel]; if (cur && cur.id){ input.setAttribute("aria-activedescendant", cur.id); cur.scrollIntoView({block:"nearest"}); }
  }
  function pick(k){ const r = results[k]; if (!r) return; dlg.close(); r.go(); }
  input.addEventListener("input", ()=>{ sel = 0; draw(); });
  input.addEventListener("keydown", e=>{
    if (e.key==="ArrowDown"){ e.preventDefault(); if (results.length){ sel = (sel+1)%results.length; mark(); } }
    else if (e.key==="ArrowUp"){ e.preventDefault(); if (results.length){ sel = (sel-1+results.length)%results.length; mark(); } }
    else if (e.key==="Enter"){ e.preventDefault(); pick(sel); }
  });
  dlg.addEventListener("click", e=>{ if (e.target===dlg) dlg.close(); });
  const opener = document.activeElement;
  dlg.addEventListener("close", ()=>{ if (opener && opener.focus && document.contains(opener)) opener.focus({preventScroll:true}); }, {once:true});
  draw();
  if (typeof dlg.showModal==="function") dlg.showModal(); else dlg.setAttribute("open","");
  input.focus();
}

/* =====================================================================
   BARRA SUPERIOR Y MENÚ LATERAL EN MÓVIL/TABLET (< 860 px)
   ===================================================================== */
const isNarrow = () => window.matchMedia && matchMedia("(max-width: 860px)").matches;
function openDrawer(){
  const side = $("#side"); side.classList.add("open"); $("#scrim").hidden = false;
  $("#menuBtn").setAttribute("aria-expanded","true"); $("#menuBtn").setAttribute("aria-label","Cerrar menú");
  requestAnimationFrame(()=>requestAnimationFrame(()=>{ const first = side.querySelector('#nav [aria-current="page"]') || side.querySelector("#nav button"); if (first) first.focus(); }));
}
function closeDrawer(refocus=true){
  const side = $("#side"); if (!side.classList.contains("open")) return;
  side.classList.remove("open"); $("#scrim").hidden = true;
  $("#menuBtn").setAttribute("aria-expanded","false"); $("#menuBtn").setAttribute("aria-label","Abrir menú");
  if (refocus) $("#menuBtn").focus();
}
function toggleTheme(){
  const cur = document.documentElement.getAttribute("data-theme"); S.theme = cur==="dark" ? "light" : "dark"; applyTheme(); save();
}
function setupChrome(){
  const mac = /Mac|iPhone|iPad/.test(navigator.platform||navigator.userAgent||"");
  $("#searchKbd").textContent = mac ? "⌘ K" : "Ctrl K";
  $("#searchBtn").addEventListener("click", openSearch);
  $("#tbSearch").addEventListener("click", openSearch);
  $("#tbTheme").addEventListener("click", toggleTheme);
  $("#menuBtn").addEventListener("click", ()=>{ $("#side").classList.contains("open") ? closeDrawer() : openDrawer(); });
  $("#scrim").addEventListener("click", ()=>closeDrawer());
  $("#nav").addEventListener("click", e=>{ if (e.target.closest("button") && isNarrow()) closeDrawer(false); });
  document.addEventListener("keydown", e=>{
    if ((e.ctrlKey || e.metaKey) && !e.altKey && (e.key==="k" || e.key==="K")){ e.preventDefault(); openSearch(); }
    else if (e.key==="Escape" && $("#side").classList.contains("open")) closeDrawer();
  });
  window.addEventListener("resize", ()=>{ if (!isNarrow()) closeDrawer(false); });
}

/* =====================================================================
   MODO APP (PWA): solo en https: o en localhost
   ===================================================================== */
function registerSW(){
  const local = ["localhost","127.0.0.1","[::1]"].includes(location.hostname);
  if (!("serviceWorker" in navigator) || !(location.protocol==="https:" || local)) return;
  window.addEventListener("load", ()=>{ navigator.serviceWorker.register("sw.js").catch(e=>console.warn("Service worker no registrado:", e)); });
}

/* =====================================================================
   ARRANQUE
   ===================================================================== */

buildNav();
buildPomo();
setupChrome();
registerSW();
$("#themeBtn").addEventListener("click", toggleTheme);
$("#importFile").addEventListener("change", handleImport);
window.addEventListener("hashchange", route);
applyTheme();
if (typeof syncInit==="function") syncInit();   // antes del primer route(): recoge el enlace del correo si llegó en el hash
route();
