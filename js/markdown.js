"use strict";
/* Lector de Markdown sin dependencias: parser + resaltado de sintaxis */
const REPO = "https://github.com/musicivargas98-maker/academia-ingenieria-software";
const MD_PATH_RE = /^(?:[\w\-]+\/)*[\w\-]+\.md$/;
const escH = s => s.replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;").replace(/"/g,"&quot;");
function slugify(t){
  return t.toLowerCase().replace(/[^\p{L}\p{N}\s_-]/gu,"").trim().replace(/\s/g,"-");
}
function plainText(s){
  return s.replace(/`([^`]*)`/g,"$1").replace(/\[([^\]]*)\]\([^)]*\)/g,"$1").replace(/[*_]{1,2}([^*_]+)[*_]{1,2}/g,"$1");
}
function resolvePath(baseDir, rel){
  const out = baseDir ? baseDir.split("/").filter(Boolean) : [];
  for (const seg of rel.split("/")){
    if (seg===".."||seg==="."||seg==="") { if (seg==="..") out.pop(); continue; }
    out.push(seg);
  }
  return out.join("/");
}
function mdLink(text, url, baseDir){
  const raw = url.replace(/&amp;/g,"&");
  if (/^https?:\/\//i.test(raw)) return '<a href="'+escH(raw)+'" target="_blank" rel="noopener">'+text+'</a>';
  if (raw.startsWith("#")) return '<a href="#" data-anchor="'+escH(raw.slice(1))+'">'+text+'</a>';
  const [rel, anchor] = raw.split("#");
  const full = resolvePath(baseDir, rel);
  if (MD_PATH_RE.test(full)) return '<a href="#lecciones/'+escH(full)+(anchor?"~"+escH(anchor):"")+'">'+text+'</a>';
  const kind = /\.[A-Za-z0-9]+$/.test(full) ? "blob" : "tree";
  return '<a href="'+REPO+'/'+kind+'/main/'+escH(full)+'" target="_blank" rel="noopener">'+text+'</a>';
}
function mdInline(s, baseDir){
  const codes = [];
  s = s.replace(/`([^`]+)`/g,(_,c)=>{ codes.push(c); return "\u0000"+(codes.length-1)+"\u0001"; });
  s = escH(s);
  s = s.replace(/!\[([^\]]*)\]\(([^)]+)\)/g,(_,a)=>a);
  s = s.replace(/\[([^\]]+)\]\(([^)\s]+)\)/g,(_,t,u)=>mdLink(t,u,baseDir));
  s = s.replace(/\*\*([^*]+)\*\*/g,"<strong>$1</strong>");
  s = s.replace(/(^|[^\w*])\*([^*\s][^*]*?)\*(?![\w*])/g,"$1<em>$2</em>");
  s = s.replace(/(^|[^\w])_([^_\s][^_]*?)_(?![\w])/g,"$1<em>$2</em>");
  return s.replace(/\u0000(\d+)\u0001/g,(_,i)=>"<code>"+escH(codes[Number(i)])+"</code>");
}

/* --- resaltado de sintaxis (tokenizador ligero) --- */
const HL = {
  python:{c:"#",tq:true,dec:true,
    kw:"False None True and as assert async await break class continue def del elif else except finally for from global if import in is lambda nonlocal not or pass raise return try while with yield match case",
    bi:"print len range int str float list dict set tuple bool open sorted sum min max abs enumerate zip map filter isinstance type super object repr round any all iter next id hash input reversed bytes Exception ValueError TypeError KeyError IndexError NotImplementedError RuntimeError self cls"},
  js:{c:"//",bc:true,bt:true,
    kw:"const let var function return if else for while do of in new class extends import from export default try catch finally throw async await typeof instanceof null undefined true false this switch case break continue interface type enum implements readonly public private protected static yield void",
    bi:"console Math JSON Object Array String Number Promise Map Set Date document window fetch require module process"},
  sql:{c:"--",ci:true,
    kw:"select from where join left right inner outer full on group by order having insert into values update set delete create table primary key foreign references index as and or not null is in like limit offset over partition distinct union all exists case when then else end begin commit rollback transaction with returning default unique check constraint alter drop view asc desc",
    bi:"count sum avg min max rank row_number coalesce now"},
  bash:{c:"#",vars:true,
    kw:"if then else elif fi for while do done in case esac function return export local",
    bi:"echo cd ls mkdir rm cp mv cat grep sudo git python python3 pip npm npx node docker kubectl curl source chmod touch find head tail wc sort uniq"},
  powershell:{c:"#",ci:true,vars:true,dash:true,
    kw:"if else elseif foreach for while function return param try catch finally throw",
    bi:"new-item get-childitem set-location remove-item write-host get-content set-content select-object where-object foreach-object winget git python"},
  c:{c:"//",bc:true,
    kw:"int char void return if else for while do struct typedef unsigned signed long short float double const static sizeof break continue switch case default enum include define func package var type go defer chan map range fn let mut impl pub use match loop trait",
    bi:"printf malloc free NULL fmt self Self"}
};
const HL_ALIAS = {py:"python",python3:"python",javascript:"js",ts:"js",typescript:"js",jsx:"js",tsx:"js",json:"js",
  sh:"bash",shell:"bash",console:"bash",zsh:"bash",yaml:"bash",yml:"bash",dockerfile:"bash",toml:"bash",
  ps1:"powershell",pwsh:"powershell",go:"c",rust:"c",rs:"c",cpp:"c","c++":"c",java:"c",h:"c",postgresql:"sql",sqlite:"sql"};
const LANG_LABEL = {python:"Python",py:"Python",python3:"Python",js:"JavaScript",javascript:"JavaScript",ts:"TypeScript",typescript:"TypeScript",
  json:"JSON",sql:"SQL",bash:"Bash",sh:"Bash",shell:"Shell",console:"Consola",powershell:"PowerShell",ps1:"PowerShell",c:"C",cpp:"C++",
  go:"Go",rust:"Rust",java:"Java",yaml:"YAML",yml:"YAML",dockerfile:"Dockerfile",toml:"TOML",html:"HTML",css:"CSS",text:"texto",txt:"texto"};
const HL_RE = {};
function hlBuild(k){
  if (HL_RE[k]) return HL_RE[k];
  const L = HL[k], parts = [], kinds = [];
  const add = (re, kind) => { parts.push("("+re.source+")"); kinds.push(kind); };
  if (L.tq) add(/[rbfRBF]{0,2}(?:"""[\s\S]*?"""|'''[\s\S]*?''')/, "s");
  if (L.bc) add(/\/\*[\s\S]*?\*\//, "c");
  add({"#":/#.*/,"//":/\/\/.*/,"--":/--.*/}[L.c], "c");
  add(/[rbfRBF]{0,2}"(?:\\.|[^"\\\n])*"|[rbfRBF]{0,2}'(?:\\.|[^'\\\n])*'/, "s");
  if (L.bt) add(/`(?:\\.|[^`\\])*`/, "s");
  add(/\b0[xXbBoO][\dA-Fa-f_]+\b|\b\d[\d_]*(?:\.\d+)?(?:[eE][+-]?\d+)?\b/, "n");
  if (L.dec) add(/@[A-Za-z_][\w.]*/, "d");
  if (L.vars) add(/\$[A-Za-z_][\w:]*/, "d");
  add(L.dash ? /[A-Za-z_][\w-]*/ : /[A-Za-z_]\w*/, "w");
  const norm = s => L.ci ? s.toLowerCase() : s;
  return HL_RE[k] = {re:new RegExp(parts.join("|"),"g"), kinds, norm,
    kw:new Set(L.kw.split(" ").map(norm)), bi:new Set(L.bi.split(" ").filter(Boolean).map(norm))};
}
function hlCode(code, lang){
  const k = HL[lang] ? lang : HL_ALIAS[lang];
  if (!k) return escH(code);
  const H = hlBuild(k), re = H.re; re.lastIndex = 0;
  let out = "", last = 0, m, prevKw = "";
  while ((m = re.exec(code))){
    if (!m[0]){ re.lastIndex++; continue; }
    out += escH(code.slice(last, m.index));
    let gi = 1; while (m[gi]===undefined) gi++;
    const kind = H.kinds[gi-1], tok = m[0]; let cls = "";
    if (kind==="w"){
      const w = H.norm(tok);
      if (H.kw.has(w)) cls = "k";
      else if (/^(def|class|function|fn|func)$/.test(prevKw)) cls = "f";
      else if (H.bi.has(w)) cls = "b";
      else if (code[re.lastIndex]==="(") cls = "f";
      prevKw = cls==="k" ? w : "";
    } else { cls = kind; prevKw = ""; }
    out += cls ? '<span class="tk-'+cls+'">'+escH(tok)+'</span>' : escH(tok);
    last = re.lastIndex;
  }
  return out + escH(code.slice(last));
}
function codeBlock(code, lang){
  lang = (lang||"").toLowerCase();
  const diagram = !lang && /[─│┌┐└┘├┤┬┴┼═║]/.test(code);
  const label = lang ? (LANG_LABEL[lang]||lang) : (diagram ? "diagrama" : "texto");
  return '<div class="codeblock'+(diagram?" diagram":"")+'"><div class="code-h"><span>'+escH(label)+
    '</span><button type="button" class="copy" aria-label="Copiar código">Copiar</button></div><pre><code>'+hlCode(code, lang)+'</code></pre></div>';
}

/* --- bloques Markdown --- */
const RE_FENCE = /^\s*```(\S*)/, RE_FENCE_END = /^\s*```\s*$/, RE_HEAD = /^(#{1,6})\s+(.*?)\s*#*\s*$/;
const RE_HR = /^\s*([-*_])(\s*\1){2,}\s*$/, RE_ITEM = /^(\s*)([-*+]|\d+[.)])\s+(.*)$/;
const RE_SEP = /^\s*\|?\s*:?-{2,}:?\s*(\|\s*:?-{2,}:?\s*)*\|?\s*$/;
function splitRow(l){
  let t = l.trim(); if (t.startsWith("|")) t = t.slice(1); if (t.endsWith("|") && !t.endsWith("\\|")) t = t.slice(0,-1);
  return t.split(/(?<!\\)\|/).map(c=>c.trim().replace(/\\\|/g,"|"));
}
function isBlockStart(l, next){
  return RE_FENCE.test(l) || RE_HEAD.test(l) || RE_HR.test(l) || /^\s*>/.test(l) || RE_ITEM.test(l) || (l.includes("|") && next!=null && RE_SEP.test(next));
}
function mdBlocks(lines, baseDir, ids){
  let out = "", i = 0; const n = lines.length;
  while (i<n){
    const l = lines[i];
    if (!l.trim()){ i++; continue; }
    let m;
    if ((m = RE_FENCE.exec(l))){
      const buf = []; i++;
      while (i<n && !RE_FENCE_END.test(lines[i])) buf.push(lines[i++]);
      i++; out += codeBlock(buf.join("\n"), m[1]); continue;
    }
    if ((m = RE_HEAD.exec(l))){
      const lvl = m[1].length; let id = slugify(plainText(m[2])), k = ids[id]||0; ids[id] = k+1; if (k) id += "-"+k;
      out += "<h"+lvl+' id="'+escH(id)+'">'+mdInline(m[2],baseDir)+"</h"+lvl+">"; i++; continue;
    }
    if (RE_HR.test(l)){ out += "<hr>"; i++; continue; }
    if (/^\s*>/.test(l)){
      const buf = []; while (i<n && /^\s*>/.test(lines[i])) buf.push(lines[i++].replace(/^\s*>\s?/,""));
      out += "<blockquote>"+mdBlocks(buf,baseDir,ids)+"</blockquote>"; continue;
    }
    if (l.includes("|") && i+1<n && RE_SEP.test(lines[i+1])){
      const head = splitRow(l); i += 2; const rows = [];
      while (i<n && lines[i].trim() && lines[i].includes("|")) rows.push(splitRow(lines[i++]));
      out += '<div class="tblwrap"><table><thead><tr>'+head.map(c=>"<th>"+mdInline(c,baseDir)+"</th>").join("")+"</tr></thead><tbody>"+
        rows.map(r=>"<tr>"+r.map(c=>"<td>"+mdInline(c,baseDir)+"</td>").join("")+"</tr>").join("")+"</tbody></table></div>"; continue;
    }
    if (RE_ITEM.test(l)){
      const stack = []; let html = "";
      while (i<n){
        const ln = lines[i];
        if (!ln.trim()){
          let j = i+1; while (j<n && !lines[j].trim()) j++;
          if (j<n && (RE_ITEM.test(lines[j]) || /^\s{2,}\S/.test(lines[j]))){ i = j; continue; } break;
        }
        const it = RE_ITEM.exec(ln);
        if (it){
          const ind = it[1].replace(/\t/g,"    ").length, tag = /\d/.test(it[2]) ? "ol" : "ul";
          while (stack.length && ind < stack[stack.length-1].ind){ html += "</li></"+stack.pop().tag+">"; }
          if (stack.length && ind === stack[stack.length-1].ind && stack[stack.length-1].tag !== tag){ html += "</li></"+stack.pop().tag+">"; }
          if (stack.length && ind === stack[stack.length-1].ind) html += "</li>";
          else { stack.push({ind,tag}); html += "<"+tag+">"; }
          const txt = it[3].replace(/^\[ \]\s*/,"☐ ").replace(/^\[[xX]\]\s*/,"☑ ");
          html += "<li>"+mdInline(txt,baseDir); i++; continue;
        }
        const fm = RE_FENCE.exec(ln);
        if (fm && /^\s+/.test(ln)){
          const buf = []; i++;
          while (i<n && !RE_FENCE_END.test(lines[i])) buf.push(lines[i++].replace(/^\s{0,6}/,""));
          i++; html += codeBlock(buf.join("\n"), fm[1]); continue;
        }
        if (/^\s{2,}\S/.test(ln)){ html += " "+mdInline(ln.trim(),baseDir); i++; continue; }
        break;
      }
      while (stack.length) html += "</li></"+stack.pop().tag+">";
      out += html; continue;
    }
    const buf = [l]; i++;
    while (i<n && lines[i].trim() && !isBlockStart(lines[i], lines[i+1])) buf.push(lines[i++]);
    out += "<p>"+mdInline(buf.map(s=>s.trim()).join(" "),baseDir)+"</p>";
  }
  return out;
}
function mdToHtml(text, path){
  const baseDir = path.includes("/") ? path.slice(0,path.lastIndexOf("/")) : "";
  return mdBlocks(text.replace(/\r/g,"").split("\n"), baseDir, {});
}

/* Versión segura para texto del usuario (Cuaderno): el HTML generado se analiza con DOMParser
   (documento inerte: no ejecuta scripts ni carga recursos) y se copia nodo a nodo solo con
   etiquetas y atributos permitidos. Así nunca se asigna innerHTML con datos del usuario. */
const SAFE_TAGS = new Set(["H1","H2","H3","H4","H5","H6","P","UL","OL","LI","BLOCKQUOTE","PRE","CODE","STRONG","EM",
  "A","TABLE","THEAD","TBODY","TR","TH","TD","HR","DIV","SPAN","BUTTON"]);
const SAFE_ATTRS = ["class","id","data-anchor","href","target","rel","type","aria-label"];
function mdToFragment(text, path){
  const doc = new DOMParser().parseFromString("<!DOCTYPE html><body>"+mdToHtml(text, path)+"</body>", "text/html");
  const frag = document.createDocumentFragment();
  const copy = (src, dst) => {
    for (const n of src.childNodes){
      if (n.nodeType===3){ dst.append(n.data); continue; }
      if (n.nodeType!==1) continue;
      if (!SAFE_TAGS.has(n.tagName)){ copy(n, dst); continue; }
      const e = document.createElement(n.tagName.toLowerCase());
      for (const a of SAFE_ATTRS){
        const v = n.getAttribute(a); if (v==null) continue;
        if (a==="href" && !/^(https?:\/\/|#)/i.test(v)) continue;
        e.setAttribute(a, v);
      }
      if (e.tagName==="A" && /^https?:/i.test(e.getAttribute("href")||"")){ e.target = "_blank"; e.rel = "noopener noreferrer"; }
      copy(n, e); dst.append(e);
    }
  };
  copy(doc.body, frag);
  return frag;
}
