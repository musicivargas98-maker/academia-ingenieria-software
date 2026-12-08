"use strict";
/* --- ejercicios interactivos --- */
function findInSection(hd, sel){
  const lvl = Number(hd.tagName[1]); let n = hd.nextElementSibling;
  while (n && !(/^H[1-6]$/.test(n.tagName) && Number(n.tagName[1])<=lvl)){
    if (n.matches(sel)) return n; const q = n.querySelector(sel); if (q) return q; n = n.nextElementSibling;
  }
  return null;
}
function placeWidget(art, prefix, make){
  const hd = [...art.querySelectorAll("h2,h3,h4")].find(x=>x.id.startsWith(prefix)); if (!hd) return;
  const lvl = Number(hd.tagName[1]); let n = hd.nextElementSibling, last = hd;
  while (n && !(/^H[1-6]$/.test(n.tagName) && Number(n.tagName[1])<=lvl)){ last = n; n = n.nextElementSibling; }
  last.after(make(hd));
}
function wFrame(title, sub, ...body){
  return h("section",{class:"widget"},h("div",{class:"w-h"},h("span",{class:"w-tag"},"🧪 Pruébalo"),h("b",null,title)),
    sub ? h("p",{class:"w-sub"},sub) : null, ...body);
}
const wCell = (k, val, cls) => h("div",{class:"w-cell"+(cls?" "+cls:"")},h("small",null,k),h("b",null,val));
function wLogic(hd){
  let A = 1, B = 0; const table = findInSection(hd,"table");
  const mkSw = (lbl,get,set) => { const b = h("button",{type:"button",class:"sw",onclick:()=>{ set(get()?0:1); draw(); }}); b._l = lbl; b._g = get; return b; };
  const sws = [mkSw("A",()=>A,x=>{A=x;}), mkSw("B",()=>B,x=>{B=x;})];
  const lamps = [["A AND B",()=>A&B],["A OR B",()=>A|B],["A XOR B",()=>A^B],["NOT A",()=>1-A]].map(([l,f])=>{ const e = h("div",{class:"lamp"}); e._l = l; e._f = f; return e; });
  function draw(){
    for (const b of sws){ const x = b._g(); b.textContent = b._l+" = "+x; b.classList.toggle("on",!!x); b.setAttribute("aria-pressed",String(!!x)); }
    for (const o of lamps){ const x = o._f(); o.textContent = ""; o.append(h("span",null,o._l),h("b",null,String(x))); o.classList.toggle("on",!!x); }
    if (table) table.querySelectorAll("tbody tr").forEach(tr=>{ const c = tr.cells; tr.classList.toggle("hl", c.length>1 && c[0].textContent.trim()===String(A) && c[1].textContent.trim()===String(B)); });
  }
  draw();
  return wFrame("Puertas lógicas en vivo","Pulsa A y B para cambiar su valor (0 = falso, 1 = verdadero). Los resultados se encienden y la fila de la tabla de arriba se ilumina.",
    h("div",{class:"w-row"},sws), h("div",{class:"lamps"},lamps));
}
function wBits(){
  let v = 202;
  const bitsEl = h("div",{class:"bits"}), out = h("div",{class:"w-grid"}), expl = h("p",{class:"w-sub mono"});
  const inp = h("input",{class:"inp",type:"number",min:-128,max:255,value:202,"aria-label":"Número decimal",
    oninput:e=>{ const x = Math.trunc(Number(e.target.value)); if (e.target.value!=="" && Number.isFinite(x) && x>=-128 && x<=255){ v = (x+256)%256; draw(false); } }});
  function draw(sync=true){
    bitsEl.textContent = "";
    for (let i=7;i>=0;i--){
      const on = (v>>i)&1;
      bitsEl.append(h("button",{type:"button",class:"bit"+(on?" on":""),"aria-label":"Bit de valor "+(1<<i)+", ahora "+on,onclick:()=>{ v ^= (1<<i); draw(); }},
        h("b",null,String(on)),h("small",null,String(1<<i))));
    }
    const sum = [7,6,5,4,3,2,1,0].filter(i=>(v>>i)&1).map(i=>1<<i);
    expl.textContent = sum.length ? sum.join(" + ")+" = "+v : "Todos los bits apagados = 0";
    out.textContent = "";
    out.append(wCell("Decimal (sin signo)",String(v)), wCell("Con signo (complemento a 2)",String(v>127?v-256:v)),
      wCell("Hexadecimal","0x"+v.toString(16).toUpperCase().padStart(2,"0")), wCell("Binario",v.toString(2).padStart(8,"0").replace(/(\d{4})(\d{4})/,"$1 $2")));
    if (sync) inp.value = v;
  }
  const btn = (l,f) => h("button",{type:"button",class:"btn sm",onclick:()=>{ f(); draw(); }},l);
  draw();
  return wFrame("Juega con 8 bits","Haz clic en cada bit para encenderlo o apagarlo, o escribe un número de −128 a 255. Prueba a sumar 1 a 127 o a 255 para ver el overflow.",
    bitsEl, expl, out,
    h("div",{class:"w-row"},h("label",{class:"small"},"Número: ",inp),
      btn("+1",()=>{ if (v===255) toast("Overflow: en 8 bits, 255 + 1 vuelve a 0"); else if (v===127) toast("Con signo: 127 + 1 da −128 (overflow)"); v = (v+1)%256; }),
      btn("Invertir bits (~)",()=>{ v = (~v)&255; }), btn("Negar (−x)",()=>{ v = (256-v)%256; }), btn("Poner en 0",()=>{ v = 0; })));
}
function wFloat(){
  const mk = (val,lbl) => h("input",{class:"inp",value:val,inputmode:"decimal","aria-label":lbl});
  const a = mk("0.1","Primer número"), b = mk("0.2","Segundo número"), c = mk("0.3","Resultado esperado"), out = h("div",{class:"w-grid"});
  const num = e => Number(e.value.trim().replace(",","."));
  function draw(){
    const x = num(a), y = num(b), z = num(c); out.textContent = "";
    if (![x,y,z].every(Number.isFinite) || [a,b,c].some(e=>!e.value.trim())){ out.append(h("p",{class:"w-sub"},"Escribe tres números válidos.")); return; }
    const s = x+y, eq = s===z, close = Math.abs(s-z) <= 1e-9*Math.max(Math.abs(s),Math.abs(z));
    out.append(wCell("a + b",String(s)), wCell("a + b == esperado",eq?"True":"False",eq?"ok":"bad"),
      wCell("math.isclose(a + b, esperado)",close?"True":"False",close?"ok":"bad"), wCell("Así se guarda «a» de verdad",x.toPrecision(25)));
  }
  [a,b,c].forEach(e=>e.addEventListener("input",draw)); draw();
  return wFrame("¿Por qué 0.1 + 0.2 no da 0.3?","El navegador usa el mismo formato IEEE 754 que Python, así que ves exactamente el mismo resultado. Cambia los números y compara.",
    h("div",{class:"w-row"},h("label",{class:"small"},"a ",a),h("label",{class:"small"},"b ",b),h("label",{class:"small"},"esperado ",c)), out);
}
function wUtf8(){
  const inp = h("input",{class:"inp wide",value:"añ😀","aria-label":"Texto a analizar"}), tb = h("div",{class:"tblwrap"}), sum = h("p",{class:"w-sub mono"});
  const enc = new TextEncoder();
  function draw(){
    const all = [...inp.value], chars = all.slice(0,40); tb.textContent = "";
    tb.append(h("table",{class:"w-table"},h("thead",null,h("tr",null,["Carácter","Code point","Bytes en UTF-8","Bytes"].map(x=>h("th",null,x)))),
      h("tbody",null,chars.map(ch=>{ const by = [...enc.encode(ch)];
        return h("tr",null,h("td",{class:"big"},ch===" "?"␣":ch),h("td",{class:"mono"},"U+"+ch.codePointAt(0).toString(16).toUpperCase().padStart(4,"0")),
          h("td",{class:"mono"},by.map(x=>x.toString(16).toUpperCase().padStart(2,"0")).join(" ")),h("td",null,String(by.length))); }))));
    sum.textContent = 'len(texto) = '+all.length+' caracteres   ·   len(texto.encode("utf-8")) = '+enc.encode(inp.value).length+' bytes'+(all.length>40?"   (la tabla muestra los 40 primeros)":"");
  }
  inp.addEventListener("input",draw); draw();
  return wFrame("Mira los bytes de tu texto","Escribe lo que quieras (prueba con tildes, ñ o emojis) y mira cuántos bytes ocupa cada carácter en UTF-8.",
    h("div",{class:"w-row"},inp), sum, tb);
}
function wRefs(){
  const steps = [
    {code:"a = [1, 2, 3]", names:{a:1}, objs:{1:[1,2,3]}, note:"Se crea una lista en el heap y el nombre a apunta a ella."},
    {code:"b = a", names:{a:1,b:1}, objs:{1:[1,2,3]}, note:"b = a NO copia la lista: ahora a y b apuntan al MISMO objeto."},
    {code:"b.append(4)", names:{a:1,b:1}, objs:{1:[1,2,3,4]}, ch:1, note:"Cambiar la lista a través de b también cambia lo que ve a: es el mismo objeto."},
    {code:"c = a.copy()", names:{a:1,b:1,c:2}, objs:{1:[1,2,3,4],2:[1,2,3,4]}, ch:2, note:"copy() crea un objeto NUEVO con los mismos elementos."},
    {code:"c.append(5)", names:{a:1,b:1,c:2}, objs:{1:[1,2,3,4],2:[1,2,3,4,5]}, ch:2, note:"Cambiar c ya no afecta a a ni a b, porque c apunta a otro objeto."}
  ];
  let i = 0;
  const codeEl = h("ol",{class:"w-code"}), board = h("div",{class:"mem"}), note = h("p",{class:"w-sub"}), pos = h("span",{class:"small muted"});
  const prev = h("button",{type:"button",class:"btn sm",onclick:()=>{ if (i>0){ i--; draw(); } }},"◀ Anterior");
  const next = h("button",{type:"button",class:"btn sm primary",onclick:()=>{ if (i<steps.length-1){ i++; draw(); } }},"Siguiente ▶");
  function draw(){
    const s = steps[i];
    codeEl.textContent = ""; steps.forEach((st,k)=>codeEl.append(h("li",{class:k===i?"cur":(k<i?"done":"")},st.code)));
    const stack = h("div",{class:"mem-col"},h("small",null,"STACK · nombres")), heap = h("div",{class:"mem-col"},h("small",null,"HEAP · objetos"));
    for (const [n,o] of Object.entries(s.names)) stack.append(h("div",{class:"mem-name c"+o},h("b",null,n),h("span",null,"  → objeto #"+o)));
    for (const [o,arr] of Object.entries(s.objs)) heap.append(h("div",{class:"mem-obj c"+o+(Number(o)===s.ch?" flash":"")},h("small",null,"objeto #"+o),h("code",null,"["+arr.join(", ")+"]")));
    board.textContent = ""; board.append(stack, heap);
    note.textContent = s.note; pos.textContent = "Paso "+(i+1)+" de "+steps.length;
    prev.disabled = i===0; next.disabled = i===steps.length-1;
  }
  draw();
  return wFrame("Ejecuta el código paso a paso","Avanza línea por línea y mira a qué objeto apunta cada nombre. Mismo color = mismo objeto en memoria.",
    h("div",{class:"mem-wrap"},codeEl,board), note, h("div",{class:"w-row"},prev,next,pos));
}

/* =====================================================================
   Widgets de las Fases 2 a 6. Todo se construye con h()/textContent.
   ===================================================================== */
const SVGNS = "http://www.w3.org/2000/svg";
function svgEl(tag, attrs, ...kids){
  const e = document.createElementNS(SVGNS, tag);
  for (const [k,v] of Object.entries(attrs||{})) e.setAttribute(k, String(v));
  for (const k of kids.flat()) if (k!=null) e.append(k.nodeType ? k : document.createTextNode(String(k)));
  return e;
}
const fmtN = n => n.toLocaleString("es-CO", {maximumFractionDigits:2});
function fmtDur(sec){
  if (!isFinite(sec)) return "∞";
  if (sec < 1e-3) return (sec*1e6).toFixed(1)+" µs";
  if (sec < 1) return (sec*1e3).toFixed(1)+" ms";
  if (sec < 120) return sec.toFixed(1)+" s";
  if (sec < 7200) return (sec/60).toFixed(1)+" min";
  if (sec < 172800) return (sec/3600).toFixed(1)+" h";
  if (sec < 3.15e7*2) return (sec/86400).toFixed(1)+" días";
  const y = sec/3.15e7; return y < 1e6 ? fmtN(Math.round(y))+" años" : "≈ 10^"+Math.floor(Math.log10(y))+" años";
}

/* --- F2 · Comparador Big O --- */
function wBigO(){
  const FN = [["O(1)",()=>1],["O(log n)",n=>Math.max(1,Math.log2(n))],["O(n)",n=>n],["O(n log n)",n=>n*Math.max(1,Math.log2(n))],["O(n²)",n=>n*n],["O(2ⁿ)",n=>Math.pow(2,n)]];
  const slider = h("input",{type:"range",min:0,max:60,step:1,value:30,"aria-label":"Tamaño de la entrada n (escala logarítmica)",class:"w-range"});
  const nLbl = h("b",{class:"mono"}), rows = h("div",{class:"bigo"});
  const nOf = x => Math.round(Math.pow(10, x/10));          // 1 … 1 000 000
  function draw(){
    const n = nOf(Number(slider.value)); nLbl.textContent = "n = "+fmtN(n);
    const vals = FN.map(([l,f])=>[l, f(n)]);
    const maxLog = Math.min(40, Math.max(1, ...vals.filter(v=>isFinite(v[1])).map(v=>Math.log10(v[1]+1))));   // escala log, tope 10^40
    rows.textContent = "";
    for (const [l,ops] of vals){
      const w = isFinite(ops) ? Math.max(1.5, Math.min(100, Math.log10(ops+1)/maxLog*100)) : 100;
      const sec = ops/1e8, slow = sec > 1;
      rows.append(h("div",{class:"bigo-row"+(slow?" slow":"")},h("span",{class:"mono"},l),
        h("div",{class:"bigo-bar"},h("i",{style:"width:"+w.toFixed(1)+"%"})),
        h("small",{class:"mono"}, (isFinite(ops) && ops<1e15 ? fmtN(Math.round(ops)) : "≈ 10^"+Math.floor(n*Math.log10(2)))+" ops · "+fmtDur(sec))));
    }
  }
  slider.addEventListener("input", draw); draw();
  return wFrame("Compara cómo crecen los algoritmos","Mueve n y mira cuántas operaciones haría cada complejidad y cuánto tardaría a 100 millones de operaciones por segundo. Las barras usan escala logarítmica: cada tramo es 10× más.",
    h("div",{class:"w-row"},h("label",{class:"small"},"Tamaño de la entrada ",slider),nLbl), rows,
    h("p",{class:"w-sub"},"Fíjate en n = 1 000 000: O(n log n) termina en una fracción de segundo, O(n²) tarda horas y O(2ⁿ) nunca terminaría. Por eso el análisis asintótico importa más que la velocidad de la máquina."));
}

/* --- F2 · Búsqueda binaria paso a paso --- */
function wBinSearch(){
  let arr = [], target = 0, lo = 0, hi = 0, mid = -1, steps = 0, found = -1, over = false;
  const cells = h("div",{class:"bs-cells"}), log = h("p",{class:"w-sub mono"}), stats = h("div",{class:"w-grid"});
  const tIn = h("input",{class:"inp",type:"number","aria-label":"Valor a buscar"});
  function fresh(){
    const set = new Set(); while (set.size<16) set.add(1+Math.floor(Math.random()*99));
    arr = [...set].sort((a,b)=>a-b); target = Math.random()<0.75 ? arr[Math.floor(Math.random()*16)] : 100; tIn.value = target; restart();
  }
  function restart(){ lo = 0; hi = arr.length-1; mid = -1; steps = 0; found = -1; over = false; log.textContent = "Pulsa «Paso» para comparar con el elemento del medio."; draw(); }
  function step(){
    if (over) return;
    if (lo>hi){ over = true; log.textContent = "lo > hi: el intervalo quedó vacío. "+target+" no está en el arreglo ("+steps+" comparaciones)."; draw(); return; }
    mid = Math.floor((lo+hi)/2); steps++;
    const v = arr[mid];
    if (v===target){ found = mid; over = true; log.textContent = "a["+mid+"] = "+v+" = "+target+" → ¡encontrado en "+steps+" comparaciones!"; }
    else if (v<target){ log.textContent = "a["+mid+"] = "+v+" < "+target+" → descartamos la mitad izquierda: lo = "+(mid+1); lo = mid+1; }
    else { log.textContent = "a["+mid+"] = "+v+" > "+target+" → descartamos la mitad derecha: hi = "+(mid-1); hi = mid-1; }
    draw();
  }
  function draw(){
    cells.textContent = "";
    arr.forEach((x,i)=>{
      const cls = "bs-cell"+(i===found?" hit":i===mid?" mid":"")+(i<lo||i>hi||over&&found<0?" out":"");
      cells.append(h("div",{class:cls},h("small",null,String(i)),h("b",null,String(x)),
        h("small",{class:"bs-tag"},(i===lo&&!over?"lo ":"")+(i===hi&&!over?"hi":""))));
    });
    stats.textContent = "";
    stats.append(wCell("Comparaciones",String(steps)), wCell("Máximo posible (⌈log₂ 17⌉)","5"), wCell("Búsqueda lineal (peor caso)","16"));
  }
  tIn.addEventListener("change", ()=>{ const x = Math.trunc(Number(tIn.value)); if (Number.isFinite(x)){ target = x; restart(); } });
  fresh();
  return wFrame("Búsqueda binaria paso a paso","Cada comparación descarta la mitad del intervalo [lo, hi]. Elige un valor y avanza con «Paso».",
    h("div",{class:"w-row"},h("label",{class:"small"},"Buscar: ",tIn),
      h("button",{class:"btn sm primary",type:"button",onclick:step},"Paso ▶"),
      h("button",{class:"btn sm",type:"button",onclick:restart},"↺ Reiniciar"),
      h("button",{class:"btn sm",type:"button",onclick:fresh},"🎲 Nuevo arreglo")), cells, log, stats);
}

/* --- F3 · Handshake TCP con pérdida de paquetes --- */
function wTcp(){
  const lossChk = h("input",{type:"checkbox","aria-label":"Simular pérdida de un paquete"});
  const seq = h("ol",{class:"tcp-log"}), stC = h("b"), stS = h("b"), note = h("p",{class:"w-sub"});
  let script = [], i = 0;
  function build(){
    const x = 1000+Math.floor(Math.random()*9000), y = 5000+Math.floor(Math.random()*4000);
    const SYN = {dir:"→", txt:"SYN  seq="+x, c:"SYN_SENT", s:"SYN_RECEIVED", n:"El cliente propone su número de secuencia inicial (ISN)."};
    const SYNACK = {dir:"←", txt:"SYN-ACK  seq="+y+" ack="+(x+1), c:"SYN_SENT", s:"SYN_RECEIVED", n:"El servidor confirma el ISN del cliente (+1) y propone el suyo."};
    const ACK = {dir:"→", txt:"ACK  seq="+(x+1)+" ack="+(y+1), c:"ESTABLISHED", s:"ESTABLISHED", n:"El cliente confirma el ISN del servidor. ¡Conexión establecida en ambos lados!"};
    const DATA = {dir:"→", txt:"GET / HTTP/1.1  (datos, seq="+(x+1)+")", c:"ESTABLISHED", s:"ESTABLISHED", n:"Ya pueden viajar datos. Cada byte tiene número de secuencia para detectar pérdidas y reordenar."};
    script = [{dir:"", txt:"", c:"CLOSED", s:"LISTEN", n:"El servidor espera conexiones (LISTEN). Pulsa «Siguiente»."}];
    if (!lossChk.checked) script.push(SYN, SYNACK, ACK, DATA);
    else {
      const k = Math.floor(Math.random()*3);
      const lost = p => ({...p, lost:true, n:"✘ El paquete "+p.txt.split(" ")[0]+" se perdió en la red."});
      if (k===0) script.push(lost({...SYN, s:"LISTEN"}), {dir:"⏱", txt:"timeout del cliente (≈1 s, luego 2 s, 4 s…)", c:"SYN_SENT", s:"LISTEN", n:"Sin respuesta, el cliente espera un tiempo creciente (backoff exponencial) y retransmite."}, SYN, SYNACK, ACK, DATA);
      if (k===1) script.push(SYN, lost(SYNACK), {dir:"⏱", txt:"timeout: ambos retransmiten", c:"SYN_SENT", s:"SYN_RECEIVED", n:"El cliente no recibe SYN-ACK y reenvía SYN; el servidor también reenvía su SYN-ACK."}, SYNACK, ACK, DATA);
      if (k===2) script.push(SYN, SYNACK, lost({...ACK, s:"SYN_RECEIVED"}), {dir:"⏱", txt:"timeout del servidor: reenvía SYN-ACK", c:"ESTABLISHED", s:"SYN_RECEIVED", n:"El cliente ya se cree conectado, pero el servidor sigue en SYN_RECEIVED y retransmite."}, ACK, DATA);
    }
    i = 0; draw();
  }
  function draw(){
    seq.textContent = "";
    script.slice(1, i+1).forEach(p=>seq.append(h("li",{class:(p.lost?"lost":"")+(p.dir==="⏱"?" tmo":"")},
      h("span",{class:"mono tcp-dir"},p.dir==="→"?"Cliente ──▶ Servidor":p.dir==="←"?"Cliente ◀── Servidor":"⏱"), h("span",{class:"mono"},p.txt))));
    const cur = script[i]; stC.textContent = cur.c; stS.textContent = cur.s; note.textContent = cur.n;
  }
  lossChk.addEventListener("change", build); build();
  return wFrame("Handshake de 3 vías de TCP","Avanza paquete a paquete y mira los estados de cada lado. Activa la pérdida para ver timeouts y retransmisiones.",
    h("div",{class:"w-grid"},h("div",{class:"w-cell"},h("small",null,"Estado del cliente"),stC),h("div",{class:"w-cell"},h("small",null,"Estado del servidor"),stS)),
    seq, note,
    h("div",{class:"w-row"},h("button",{class:"btn sm primary",type:"button",onclick:()=>{ if (i<script.length-1){ i++; draw(); } }},"Siguiente ▶"),
      h("button",{class:"btn sm",type:"button",onclick:build},"↺ Reiniciar"),
      h("label",{class:"small"},lossChk," Simular pérdida de un paquete (al azar)")));
}

/* --- F3 · Deadlock con 2 hilos y 2 mutex --- */
function wDeadlock(){
  let ordered = false, i = 0, plan = [];
  const lockA = h("div",{class:"lock"}), lockB = h("div",{class:"lock"}), t1 = h("div",{class:"thr"}), t2 = h("div",{class:"thr"});
  const log = h("ol",{class:"w-code"}), note = h("p",{class:"w-sub"}), modeBtn = h("button",{class:"btn sm",type:"button",onclick:()=>{ ordered = !ordered; build(); }});
  function build(){
    // Cada paso: [hilo, acción, recurso]
    plan = ordered
      ? [["T1","lock","A"],["T2","wait","A"],["T1","lock","B"],["T1","work"],["T1","unlock","B"],["T1","unlock","A"],["T2","lock","A"],["T2","lock","B"],["T2","work"],["T2","unlock","B"],["T2","unlock","A"]]
      : [["T1","lock","A"],["T2","lock","B"],["T1","wait","B"],["T2","wait","A"]];
    i = 0; modeBtn.textContent = ordered ? "Volver al orden peligroso" : "🛡 Prevenir: ordenar los locks (siempre A → B)"; draw();
  }
  function state(){
    const own = {A:null,B:null}, st = {T1:"listo", T2:"listo"};
    for (const [t,a,r] of plan.slice(0,i)){
      if (a==="lock"){ own[r] = t; st[t] = "tiene "+Object.keys(own).filter(k=>own[k]===t).join(" y "); }
      if (a==="unlock"){ own[r] = null; const left = Object.keys(own).filter(k=>own[k]===t); st[t] = left.length ? "tiene "+left.join(" y ") : "terminó ✔"; }
      if (a==="wait") st[t] = "⏳ bloqueado esperando "+r+" (lo tiene "+own[r]+")";
      if (a==="work") st[t] = "trabajando en la sección crítica";
    }
    return {own, st};
  }
  const code = t => ordered ? (t+": lock(A); lock(B); …; unlock(B); unlock(A)") : (t==="T1" ? "T1: lock(A); lock(B); …" : "T2: lock(B); lock(A); …");
  function draw(){
    const {own, st} = state(), dead = !ordered && i===plan.length;
    lockA.textContent = ""; lockB.textContent = "";
    lockA.append(h("small",null,"mutex A"),h("b",null,own.A ? "🔒 "+own.A : "🔓 libre"));
    lockB.append(h("small",null,"mutex B"),h("b",null,own.B ? "🔒 "+own.B : "🔓 libre"));
    t1.textContent = ""; t2.textContent = "";
    t1.append(h("small",{class:"mono"},code("T1")),h("b",null,st.T1)); t2.append(h("small",{class:"mono"},code("T2")),h("b",null,st.T2));
    [t1,t2].forEach(e=>e.classList.toggle("dead", dead));
    log.textContent = ""; plan.slice(0,i).forEach(([t,a,r])=>log.append(h("li",{class:"done"},t+": "+({lock:"lock("+r+") ✔",wait:"lock("+r+") → espera",unlock:"unlock("+r+")",work:"usa A y B"})[a])));
    note.textContent = dead ? "💀 DEADLOCK: T1 espera a B (lo tiene T2) y T2 espera a A (lo tiene T1). Espera circular: ninguno avanzará jamás."
      : i===plan.length ? "✅ Ambos terminaron. Con un orden global de adquisición no puede formarse un ciclo de espera (se rompe la condición de espera circular)."
      : ordered ? "Los dos hilos piden siempre A antes que B: quien no consigue A espera sin retener nada." : "Cada hilo toma un lock y luego pide el otro. Avanza y observa…";
  }
  build();
  return wFrame("Provoca (y evita) un deadlock","Dos hilos, dos mutex. Avanza el planificador paso a paso. Luego activa la prevención por orden de locks.",
    h("div",{class:"dl-grid"},t1,h("div",{class:"dl-locks"},lockA,lockB),t2), note, log,
    h("div",{class:"w-row"},h("button",{class:"btn sm primary",type:"button",onclick:()=>{ if (i<plan.length){ i++; draw(); } }},"Paso del planificador ▶"),
      h("button",{class:"btn sm",type:"button",onclick:build},"↺ Reiniciar"), modeBtn));
}

/* --- F4 · Decodificador de JWT --- */
const JWT_SAMPLE = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiJ1c3JfMTAyNCIsIm5hbWUiOiJBbmEgR8OzbWV6Iiwicm9sZSI6ImVkaXRvciIsImlhdCI6MTc2NzIyNTYwMCwiZXhwIjoxNzY3MjI5MjAwfQ.C5yUCHiv24dRNlyBKMi5Sv5Noj1eeOInh8_7y56zYYk";
function b64urlDecode(s){
  const b = s.replace(/-/g,"+").replace(/_/g,"/") + "===".slice((s.length+3)%4);
  const bin = atob(b); return new TextDecoder().decode(Uint8Array.from(bin, c=>c.charCodeAt(0)));
}
const b64urlBytes = bytes => btoa(String.fromCharCode(...new Uint8Array(bytes))).replace(/\+/g,"-").replace(/\//g,"_").replace(/=+$/,"");
function wJwt(){
  const ta = h("textarea",{class:"inp mono jwt-in",rows:4,spellcheck:"false","aria-label":"Token JWT"}); ta.value = JWT_SAMPLE;
  const parts = h("div",{class:"jwt-parts"}), hdr = h("pre",{class:"cmd"}), pay = h("pre",{class:"cmd"}), claims = h("div",{class:"w-grid"}), msg = h("p",{class:"w-sub"});
  const secret = h("input",{class:"inp wide",value:"secreto-de-ejemplo","aria-label":"Secreto HMAC para verificar"}), verOut = h("p",{class:"w-sub"});
  function draw(){
    const tok = ta.value.trim().replace(/\s+/g,""), seg = tok.split(".");
    parts.textContent = ""; hdr.textContent = ""; pay.textContent = ""; claims.textContent = ""; msg.textContent = ""; verOut.textContent = "";
    if (seg.length!==3){ msg.textContent = "Un JWT tiene 3 partes separadas por puntos: header.payload.firma (encontré "+seg.length+")."; return; }
    ["h","p","s"].forEach((c,k)=>{ if (k) parts.append(h("b",null,".")); parts.append(h("span",{class:"jp-"+c},seg[k])); });
    let H, Pl;
    try { H = JSON.parse(b64urlDecode(seg[0])); hdr.textContent = JSON.stringify(H,null,2); } catch(e){ hdr.textContent = "Header inválido: no es Base64URL de un JSON."; }
    try { Pl = JSON.parse(b64urlDecode(seg[1])); pay.textContent = JSON.stringify(Pl,null,2); } catch(e){ pay.textContent = "Payload inválido: no es Base64URL de un JSON."; }
    if (Pl && typeof Pl==="object"){
      const d = x => typeof x==="number" ? new Date(x*1000).toLocaleString("es-CO") : "—";
      claims.append(wCell("Emitido (iat)", d(Pl.iat)), wCell("Expira (exp)", d(Pl.exp), typeof Pl.exp==="number" ? (Pl.exp*1000<Date.now() ? "bad" : "ok") : ""),
        wCell("Algoritmo", H && H.alg ? String(H.alg) : "—", H && String(H.alg).toLowerCase()==="none" ? "bad" : ""));
    }
    msg.textContent = H && String(H.alg).toLowerCase()==="none" ? "⚠ alg «none» significa SIN firma: un servidor nunca debe aceptarlo."
      : "Cualquiera puede leer el header y el payload: solo están codificados en Base64URL, no cifrados. No pongas secretos ni datos sensibles en un JWT.";
  }
  async function verify(){
    const seg = ta.value.trim().replace(/\s+/g,"").split(".");
    if (seg.length!==3){ verOut.textContent = "Primero pega un token con 3 partes."; return; }
    if (!(window.crypto && crypto.subtle)){ verOut.textContent = "Este navegador solo permite la verificación en una página https:// o localhost. La idea: HMAC-SHA256(header + \".\" + payload, secreto) debe ser igual a la firma."; return; }
    const enc = new TextEncoder();
    const key = await crypto.subtle.importKey("raw", enc.encode(secret.value), {name:"HMAC", hash:"SHA-256"}, false, ["sign"]);
    const sig = b64urlBytes(await crypto.subtle.sign("HMAC", key, enc.encode(seg[0]+"."+seg[1])));
    verOut.textContent = sig===seg[2] ? "✅ Firma válida: el token no fue modificado y lo emitió quien conoce el secreto."
      : "✘ Firma inválida: el contenido fue alterado o el secreto no coincide. Un servidor debe rechazar este token.";
  }
  ta.addEventListener("input", draw); draw();
  return wFrame("Decodifica un JWT","Pega un token (todo ocurre en tu navegador; aun así, no pegues tokens reales de producción). Prueba a cambiar una letra del payload y verifica la firma.",
    ta, h("div",{class:"mono jwt-show"},parts),
    h("div",{class:"jwt-cols"},h("div",null,h("small",{class:"jp-h"},"HEADER · algoritmo y tipo"),hdr),h("div",null,h("small",{class:"jp-p"},"PAYLOAD · claims (datos)"),pay)),
    claims, msg,
    h("p",{class:"w-sub"},h("b",{class:"jp-s"},"FIRMA: ")," HMAC-SHA256(base64url(header) + \".\" + base64url(payload), secreto). Sin el secreto nadie puede generar una firma válida, pero cualquiera puede leer el contenido."),
    h("div",{class:"w-row"},h("label",{class:"small"},"Secreto: ",secret),h("button",{class:"btn sm primary",type:"button",onclick:verify},"Verificar firma"),
      h("button",{class:"btn sm",type:"button",onclick:()=>{ ta.value = JWT_SAMPLE; secret.value = "secreto-de-ejemplo"; draw(); }},"↺ Token de ejemplo")), verOut);
}

/* --- F4 · Visualizador de JOIN --- */
function wJoin(){
  const clientes = [[1,"Ana"],[2,"Luis"],[3,"Marta"],[4,"Pedro"]];
  const pedidos = [[101,1,"120 000"],[102,1,"35 000"],[103,3,"80 000"],[104,9,"15 000"]];
  const KINDS = {INNER:"Solo filas con pareja en ambas tablas.", LEFT:"Todas las de la izquierda (clientes); NULL donde no hay pedido.",
    RIGHT:"Todos los de la derecha (pedidos); NULL donde el cliente no existe.", FULL:"Todo de ambos lados, emparejando cuando se puede."};
  let kind = "INNER";
  const chips = h("div",{class:"row"}), venn = h("div",{class:"venn"}), sql = h("pre",{class:"cmd"}), res = h("div",{class:"tblwrap"}), expl = h("p",{class:"w-sub"});
  const NULL = h("span",{class:"null"},"NULL");
  function rows(){
    const out = [];
    for (const [cid,nom] of clientes){
      const ps = pedidos.filter(p=>p[1]===cid);
      if (ps.length) ps.forEach(p=>out.push([cid,nom,p[0],p[2]]));
      else if (kind==="LEFT"||kind==="FULL") out.push([cid,nom,null,null]);
    }
    if (kind==="RIGHT"||kind==="FULL") pedidos.filter(p=>!clientes.some(c=>c[0]===p[1])).forEach(p=>out.push([null,null,p[0],p[2]]));
    if (kind==="RIGHT") return out.filter(r=>r[2]!==null);
    return out;
  }
  function draw(){
    chips.textContent = "";
    Object.keys(KINDS).forEach(k=>chips.append(h("button",{class:"chip",type:"button","aria-pressed":kind===k,onclick:()=>{ kind = k; draw(); }},k+" JOIN")));
    const L = kind==="LEFT"||kind==="FULL", R = kind==="RIGHT"||kind==="FULL";
    venn.textContent = "";
    venn.append(svgEl("svg",{viewBox:"0 0 220 120",role:"img","aria-label":kind+" JOIN"},
      svgEl("defs",null,svgEl("clipPath",{id:"vc-l"},svgEl("circle",{cx:85,cy:60,r:48})),svgEl("clipPath",{id:"vc-r"},svgEl("circle",{cx:135,cy:60,r:48}))),
      svgEl("circle",{cx:85,cy:60,r:48,class:"v-side"+(L?" on":"")}), svgEl("circle",{cx:135,cy:60,r:48,class:"v-side"+(R?" on":"")}),
      svgEl("circle",{cx:135,cy:60,r:48,class:"v-mid","clip-path":"url(#vc-l)"}),
      svgEl("circle",{cx:85,cy:60,r:48,class:"v-ring"}), svgEl("circle",{cx:135,cy:60,r:48,class:"v-ring"}),
      svgEl("text",{x:40,y:115,class:"v-t"},"clientes"), svgEl("text",{x:140,y:115,class:"v-t"},"pedidos")));
    sql.textContent = "SELECT c.id, c.nombre, p.id AS pedido, p.total\nFROM clientes c\n"+kind+(kind==="INNER"?"":" OUTER")+" JOIN pedidos p ON p.cliente_id = c.id;";
    const rs = rows(), cell = x => x===null ? NULL.cloneNode(true) : String(x);
    res.textContent = "";
    res.append(h("table",{class:"w-table"},h("thead",null,h("tr",null,["c.id","c.nombre","pedido","total"].map(x=>h("th",null,x)))),
      h("tbody",null,rs.map(r=>h("tr",{class:r.includes(null)?"has-null":""},r.map(x=>h("td",null,cell(x))))))));
    expl.textContent = KINDS[kind]+" Resultado: "+rs.length+" filas. Pedro no tiene pedidos y el pedido 104 apunta a un cliente 9 que no existe.";
  }
  draw();
  return wFrame("Visualiza los JOIN","Dos tablas pequeñas: clientes y pedidos. Cambia el tipo de JOIN y compara qué filas aparecen y dónde surge NULL.",
    chips, h("div",{class:"join-wrap"},venn,h("div",null,sql,res)), expl,
    h("p",{class:"w-sub"},"Truco: «clientes sin pedidos» = LEFT JOIN … WHERE p.id IS NULL (anti-join). Nota: MySQL no tiene FULL JOIN; se emula con LEFT JOIN UNION RIGHT JOIN."));
}

/* --- F5 · Calculadora de quórum Raft --- */
function wRaft(){
  let n = 5, down = 0;
  const nIn = h("input",{type:"range",min:1,max:9,value:5,class:"w-range","aria-label":"Número de nodos"});
  const dIn = h("input",{type:"range",min:0,max:5,value:0,class:"w-range","aria-label":"Nodos caídos"});
  const nodes = h("div",{class:"raft-nodes"}), out = h("div",{class:"w-grid"}), warn = h("p",{class:"w-sub"}), verdict = h("p",{class:"w-sub"});
  function draw(){
    n = Number(nIn.value); dIn.max = n; down = Math.min(Number(dIn.value), n); dIn.value = down;
    const q = Math.floor(n/2)+1, tol = n-q, alive = n-down, ok = alive>=q;
    nodes.textContent = "";
    for (let k=0;k<n;k++) nodes.append(h("div",{class:"rnode"+(k>=n-down?" down":k===0&&ok?" leader":""),title:k>=n-down?"caído":k===0&&ok?"líder":"seguidor"},k>=n-down?"✘":k===0&&ok?"★":"●"));
    out.textContent = "";
    out.append(wCell("Nodos",String(n)), wCell("Quórum (mayoría) = ⌊n/2⌋+1",String(q)), wCell("Fallos tolerados",String(tol)), wCell("Vivos",alive+" / "+n, ok?"ok":"bad"));
    verdict.textContent = ok ? "✅ Con "+alive+" nodos vivos hay mayoría: se puede elegir líder y confirmar (commit) escrituras."
      : "✘ Solo "+alive+" vivos y el quórum es "+q+": el clúster no puede elegir líder ni confirmar escrituras (se vuelve no disponible para mantenerse consistente: CP).";
    warn.textContent = n%2===0 ? "⚠ Con "+n+" nodos (par) toleras los mismos fallos que con "+(n-1)+" ("+tol+"), pero necesitas más votos y más máquinas. Por eso Raft se despliega con 3, 5 o 7 nodos." : "";
    warn.classList.toggle("warn-txt", n%2===0);
  }
  nIn.addEventListener("input", draw); dIn.addEventListener("input", draw); draw();
  return wFrame("Calculadora de quórum (Raft)","Elige el tamaño del clúster y tumba nodos. ★ = líder.",
    h("div",{class:"w-row"},h("label",{class:"small"},"Nodos: ",nIn),h("label",{class:"small"},"Caídos: ",dIn)), nodes, out, verdict, warn);
}

/* --- F5 · SLO y presupuesto de error --- */
function wSlo(){
  let slo = 99.9;
  const chips = h("div",{class:"row"}), custom = h("input",{class:"inp",type:"number",min:90,max:99.9999,step:0.001,value:99.9,"aria-label":"SLO personalizado en %"});
  const out = h("div",{class:"w-grid"}), used = h("input",{class:"inp",type:"number",min:0,step:1,value:10,"aria-label":"Minutos de caída este mes"}), budget = h("div"), note = h("p",{class:"w-sub"});
  const MONTH = 30*24*60, YEAR = 365*24*60, WEEK = 7*24*60;
  const fm = mins => mins >= 1440 ? (mins/1440).toFixed(2)+" días" : mins >= 60 ? Math.floor(mins/60)+" h "+Math.round(mins%60)+" min" : mins >= 1 ? mins.toFixed(1)+" min" : (mins*60).toFixed(1)+" s";
  function draw(){
    chips.textContent = "";
    [99,99.9,99.95,99.99].forEach(x=>chips.append(h("button",{class:"chip",type:"button","aria-pressed":slo===x,onclick:()=>{ slo = x; custom.value = x; draw(); }},x+" %")));
    const f = 1 - slo/100, bud = MONTH*f;
    out.textContent = "";
    out.append(wCell("Caída permitida por semana",fm(WEEK*f)), wCell("Por mes (30 días)",fm(bud)), wCell("Por año",fm(YEAR*f)), wCell("«Nueves»",String((-Math.log10(f)).toFixed(1))));
    const u = Math.max(0, Number(used.value)||0), p = bud>0 ? Math.round(u/bud*100) : 100;
    budget.textContent = "";
    budget.append(h("div",{class:"row spread small"},h("span",null,"Presupuesto de error consumido este mes"),h("b",null,p+" %")), bar(Math.min(100,p), p>=100?"bad":p>=75?"warn":"ok"));
    note.textContent = p>=100 ? "🚨 Presupuesto agotado: congela lanzamientos arriesgados y prioriza fiabilidad hasta el próximo periodo."
      : p>=75 ? "⚠ Queda poco presupuesto: lanza con cuidado (canary, feature flags) y revisa las causas de las caídas."
      : "✅ Hay presupuesto: puedes lanzar funcionalidades nuevas. Un SLO más alto no siempre es mejor: cada nueve extra cuesta mucho más.";
  }
  custom.addEventListener("input", ()=>{ const x = Number(custom.value); if (x>=90 && x<100){ slo = x; draw(); } });
  used.addEventListener("input", draw); draw();
  return wFrame("Calculadora de SLO y presupuesto de error","Elige un objetivo de disponibilidad y mira cuánta caída te permite. Luego anota cuántos minutos llevas caído este mes.",
    chips, h("div",{class:"w-row"},h("label",{class:"small"},"Otro SLO (%): ",custom)), out,
    h("div",{class:"w-row"},h("label",{class:"small"},"Minutos de caída este mes: ",used)), budget, note);
}

/* --- F6 · Tokens, ventana de contexto y costo --- */
function wTokens(){
  const ta = h("textarea",{class:"inp",rows:5,"aria-label":"Texto del prompt"});
  ta.value = "Eres un asistente de soporte. Responde en español, con pasos numerados y citando el artículo de la base de conocimiento que uses.\n\nPregunta del cliente: no puedo restablecer mi contraseña, el correo nunca llega.";
  const num = (v,lbl,st) => h("input",{class:"inp",type:"number",min:0,step:st||"any",value:v,"aria-label":lbl});
  const ctx = h("select",{class:"inp","aria-label":"Ventana de contexto"},[8000,32000,128000,200000,1000000].map(x=>h("option",{value:x,selected:x===200000},fmtN(x)+" tokens")));
  const extra = num(3000,"Tokens de contexto adicional (documentos RAG, historial)",100), outT = num(500,"Tokens de salida esperados",50);
  const pIn = num(3,"Precio por millón de tokens de entrada (USD)",0.01), pOut = num(15,"Precio por millón de tokens de salida (USD)",0.01), reqs = num(1000,"Peticiones por día",1);
  const out = h("div",{class:"w-grid"}), fill = h("div"), note = h("p",{class:"w-sub"});
  function draw(){
    const t = ta.value, words = (t.match(/\S+/g)||[]).length, est = Math.ceil(Math.max(words*1.4, t.length/4));
    const inTok = est + Math.max(0,Number(extra.value)||0), oT = Math.max(0,Number(outT.value)||0), win = Number(ctx.value), used = inTok+oT;
    const cost = inTok/1e6*(Number(pIn.value)||0) + oT/1e6*(Number(pOut.value)||0), day = cost*(Math.max(0,Number(reqs.value)||0));
    out.textContent = "";
    out.append(wCell("Tokens del texto (aprox.)",fmtN(est)), wCell("Entrada total",fmtN(inTok)), wCell("Costo por petición","US$ "+cost.toFixed(5)),
      wCell("Costo por día / mes","US$ "+day.toFixed(2)+" / "+(day*30).toFixed(2)));
    const p = Math.min(100, used/win*100);
    fill.textContent = "";
    fill.append(h("div",{class:"row spread small"},h("span",null,"Uso de la ventana de contexto (entrada + salida)"),h("b",null,p.toFixed(p<1?2:1)+" %")), bar(Math.round(p), p>=90?"bad":p>=60?"warn":"ok"));
    note.textContent = used>win ? "✘ No cabe: recorta el historial, recupera menos fragmentos o resume antes de enviar."
      : "La salida suele costar varias veces más que la entrada. Para ahorrar: recorta el contexto, usa caché de prompts y limita max_tokens.";
  }
  [ta,extra,outT,pIn,pOut,reqs].forEach(e=>e.addEventListener("input",draw)); ctx.addEventListener("change",draw); draw();
  return wFrame("Estimador de tokens, contexto y costo","Escribe un prompt y ajusta el contexto extra. La estimación es aproximada (≈ 4 caracteres o ¾ de palabra por token en inglés; en español hay algo más de tokens por palabra). Los precios son de ejemplo: consulta los vigentes de tu proveedor.",
    ta, h("div",{class:"w-row"},h("label",{class:"small"},"Ventana: ",ctx),h("label",{class:"small"},"Contexto extra: ",extra),h("label",{class:"small"},"Salida: ",outT)),
    h("div",{class:"w-row"},h("label",{class:"small"},"US$/M entrada: ",pIn),h("label",{class:"small"},"US$/M salida: ",pOut),h("label",{class:"small"},"Peticiones/día: ",reqs)),
    out, fill, note);
}

/* --- F6 · Chunking con solapamiento para RAG --- */
function wChunk(){
  const ta = h("textarea",{class:"inp",rows:5,"aria-label":"Texto a trocear"});
  ta.value = "Para restablecer la contraseña, abre Configuración y elige Seguridad. Pulsa «Olvidé mi contraseña» y escribe tu correo. Recibirás un enlace válido durante 30 minutos. Si el correo no llega, revisa la carpeta de spam y confirma que el dominio no esté bloqueado. Las cuentas empresariales usan inicio de sesión único: en ese caso el administrador debe restablecerla desde el panel de identidad.";
  const size = h("input",{type:"range",min:5,max:60,value:20,class:"w-range","aria-label":"Tamaño del fragmento en palabras"});
  const ov = h("input",{type:"range",min:0,max:30,value:5,class:"w-range","aria-label":"Solapamiento en palabras"});
  const sLbl = h("b",{class:"mono"}), oLbl = h("b",{class:"mono"}), list = h("div",{class:"chunks"}), out = h("div",{class:"w-grid"}), note = h("p",{class:"w-sub"});
  function draw(){
    const words = ta.value.split(/\s+/).filter(Boolean), sz = Number(size.value), o = Math.min(Number(ov.value), sz-1);
    sLbl.textContent = sz+" palabras"; oLbl.textContent = o+" palabras";
    const chunks = [];
    for (let i=0; i<words.length; i+=sz-o){ chunks.push([i, Math.min(words.length, i+sz)]); if (i+sz>=words.length) break; }
    list.textContent = "";
    chunks.forEach(([a,b],k)=>{
      const prevEnd = k ? chunks[k-1][1] : a;
      list.append(h("div",{class:"chunk c"+(k%4)},h("small",{class:"mono"},"#"+(k+1)+" · palabras "+(a+1)+"–"+b),
        h("p",null, a<prevEnd ? h("mark",null,words.slice(a,prevEnd).join(" ")) : null, (a<prevEnd?" ":"")+words.slice(Math.max(a,prevEnd),b).join(" "))));
    });
    const total = chunks.reduce((s,[a,b])=>s+(b-a),0);
    out.textContent = "";
    out.append(wCell("Palabras",String(words.length)), wCell("Fragmentos",String(chunks.length)), wCell("Texto indexado",total+" palabras"),
      wCell("Duplicado por solapamiento",words.length ? Math.round((total-words.length)/words.length*100)+" %" : "0 %"));
    note.textContent = o===0 ? "Sin solapamiento, una idea cortada justo en el límite queda partida en dos fragmentos y ninguno la responde completa."
      : "Lo resaltado se repite del fragmento anterior: así una frase cortada en el borde aparece completa en algún fragmento. Más solapamiento = más contexto, pero más costo de indexado.";
  }
  [ta,size,ov].forEach(e=>e.addEventListener("input",draw)); draw();
  return wFrame("Simulador de chunking con solapamiento","Ajusta el tamaño del fragmento y el solapamiento y observa cómo se trocea el documento antes de calcular embeddings.",
    ta, h("div",{class:"w-row"},h("label",{class:"small"},"Tamaño ",size),sLbl,h("label",{class:"small"},"Solapamiento ",ov),oLbl), out, list, note);
}

/* Dónde se inserta cada widget: ruta de la lección → [prefijo del id del encabezado, constructor]. */
const WIDGETS = {
  "fases/fase_01/modulo_01.md":[["21-",wLogic],["31-",wBits],["34-",wFloat],["4-texto",wUtf8],["51-",wRefs]],
  "fases/fase_02/modulo_01.md":[["81-",wBigO]],
  "fases/fase_02/modulo_03.md":[["3-búsqueda-binaria",wBinSearch]],
  "fases/fase_03/modulo_03.md":[["4-deadlock",wDeadlock]],
  "fases/fase_03/modulo_04.md":[["32-tcp",wTcp]],
  "fases/fase_04/modulo_02.md":[["13-join",wJoin]],
  "fases/fase_04/modulo_03.md":[["33-jwt",wJwt]],
  "fases/fase_05/modulo_01.md":[["71-raft",wRaft]],
  "fases/fase_05/modulo_04.md":[["21-sli",wSlo]],
  "fases/fase_06/modulo_01.md":[["32-troceado",wChunk],["6-costo",wTokens]]
};
