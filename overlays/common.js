// Live settings from the control panel. Every page listens here.
const Q=new URLSearchParams(location.search);
const el=(t,c,txt)=>{const e=document.createElement(t);if(c)e.className=c;if(txt!=null)e.textContent=txt;return e};
let S=null; const subs=[];
const AWAY=!['127.0.0.1','localhost'].includes(location.hostname);if(AWAY)document.body?.classList.add('away');      // opened on a phone or tablet
function onState(f){subs.push(f);if(S)f(S)}
const ALSO=document.currentScript?.dataset.also||'';      // extra news this page wants
const evs=[]; function onEvent(f){evs.push(f)}
(function connect(){
  const es=new WebSocket(`ws://${location.host}/api/events${ALSO?'?also='+ALSO:''}`);
  es.onmessage=m=>{const d=JSON.parse(m.data);
    if(d.type==='state'){if(S&&d.state.version&&S.version&&d.state.version!==S.version)return location.reload();S=d.state;S.off=S.now?S.now*1000-Date.now():0;subs.forEach(f=>f(S))} else evs.forEach(f=>f(d))};      // the app was updated: load the new page
  es.onclose=()=>{if(AWAY)fetch('/base.css').then(r=>{if(r.status===401)location.href='/'}).catch(()=>{});setTimeout(connect,2000)};      // a removed phone goes back to the code page
})();
// Adire cloth tile: four resist-dye motifs, drawn as one repeating SVG.
function adire(line,op){
  const s=`<svg xmlns='http://www.w3.org/2000/svg' width='240' height='240' fill='none' stroke='${line}' stroke-opacity='${op}' stroke-width='3'>
  <path d='M0 0H240V240H0ZM120 0V240M0 120H240'/>
  <circle cx='60' cy='60' r='46'/><circle cx='60' cy='60' r='32'/><circle cx='60' cy='60' r='18'/><circle cx='60' cy='60' r='5' fill='${line}' fill-opacity='${op}'/>
  <path d='M180 12L228 60L180 108L132 60ZM180 32L208 60L180 88L152 60ZM180 50L190 60L180 70L170 60Z'/>
  <path d='M12 228V132L60 180ZM108 228V132L60 180ZM24 132H96L60 168ZM24 228H96L60 192Z'/>
  <path d='M132 144Q144 132 156 144T180 144T204 144T228 144M132 168Q144 156 156 168T180 168T204 168T228 168M132 192Q144 180 156 192T180 192T204 192T228 192M132 216Q144 204 156 216T180 216T204 216T228 216'/>
  </svg>`;
  return `url("data:image/svg+xml,${encodeURIComponent(s)}")`;
}
const post=(u,b)=>fetch(u,{method:'POST',headers:{'Content-Type':'application/json','X-Naija':'1'},body:JSON.stringify(b||{})}).then(r=>r.json());

// Church looks. Each sets the colours of every church graphic; Gold light also adds warm light behind title cards.
const LOOKS={standard:{n:'Standard (blue and gold)'},glory:{n:'Gold light (gold and deep red)',c:{accent:'#F2B451',a2:'#FFE08C',ink:'#5A0707',ink2:'#8E120E',soft:'#FFD9A0'}},
  royal:{n:'Royal (purple and gold)',c:{accent:'#E8B830',a2:'#FFE38A',ink:'#2A0F4A',ink2:'#4B1E80',soft:'#D9C8F5'}},
  ocean:{n:'Ocean (navy and sky blue)',c:{accent:'#38BDF8',a2:'#A5E4FF',ink:'#0A1F3D',ink2:'#123A6B',soft:'#C4DDF5'}},
  emerald:{n:'Emerald (green and gold)',c:{accent:'#F5C542',a2:'#FFE59A',ink:'#06301F',ink2:'#0E5236',soft:'#BFE8D2'}},
  kente:{n:'Kente (black, gold, green, red)',c:{accent:'#F4B400',a2:'#3DBE6A',ink:'#141414',ink2:'#2B2B2B',soft:'#FFD966'}},
  wine:{n:'Wine (burgundy and rose)',c:{accent:'#F49AB5',a2:'#FFD0DD',ink:'#3B0A1C',ink2:'#651532',soft:'#F3C6D4'}},
  sunrise:{n:'Sunrise (orange and cream)',c:{accent:'#FF8A3D',a2:'#FFD9A8',ink:'#3A1606',ink2:'#6B2A0C',soft:'#FFE1C4'}},
  silver:{n:'Midnight silver (black and silver)',c:{accent:'#D6DAE3',a2:'#FFFFFF',ink:'#0E1016',ink2:'#232733',soft:'#B9BFCC'}},
  teal:{n:'Teal (teal and coral)',c:{accent:'#FF7A6B',a2:'#FFC2B8',ink:'#063238',ink2:'#0B4F57',soft:'#BDE6E6'}},
  harvest:{n:'Harvest (brown and wheat)',c:{accent:'#E9C46A',a2:'#F7E3A8',ink:'#2E1D10',ink2:'#4F3420',soft:'#EED9B9'}}};
// Colours for this game, with your own accent on top.
function theme(game){const g=S.games[game]||S.games.variety,r=document.documentElement.style;r.setProperty('--accent',S.accents[game]||g.accent);for(const k of['a2','ink','ink2','soft'])r.setProperty('--'+k,g[k]);
  const lk=g.kind==='church'?S.studio?.look:'',gl=lk==='glory';document.body.classList.toggle('glory',gl);
  if(LOOKS[lk]?.c)for(const[k,v]of Object.entries(LOOKS[lk].c))r.setProperty('--'+k,v);
  document.body.classList.toggle('church',g.kind==='church');document.body.classList.toggle('still',!S.motion);fonts();return g}
// Your fonts: added font files, or fonts installed on this PC (used by name). Text size: percent for all, times percent per graphic.
let fontsDone='';function fonts(){const t=S.studio?.text||{},list=JSON.stringify(S.fonts||[]);
  if(list!==fontsDone){fontsDone=list;let st=document.getElementById('myfonts');if(!st){st=document.createElement('style');st.id='myfonts';document.head.append(st)}
    st.textContent=(S.fonts||[]).map(f=>`@font-face{font-family:"${fontName(f)}";src:url("/myfonts/${encodeURIComponent(f)}")}`).join('\n')}
  const r=document.documentElement.style,q=n=>`"${n.replace(/"/g,'')}",NotoSans,sans-serif`;
  document.body.classList.toggle('tf',!!t.font);document.body.classList.toggle('hf',!!t.head);if(t.font)r.setProperty('--tf',q(t.font));if(t.head)r.setProperty('--hf',q(t.head))}
const fontName=f=>f.replace(/\.[^.]+$/,'').replace(/[-_]+/g,' ');
const TS=k=>{const t=S.studio?.text||{};return((t.scale||100)/100)*((t[k]||t.other||100)/100)};
// The time on the streaming PC, so every page and screen shows the same time. S.off is the difference to this device's clock.
const clockText=(d,h24,secs)=>{const p=n=>String(n).padStart(2,'0');let h=d.getHours();const ap=h24?'':h<12?' AM':' PM';if(!h24)h=h%12||12;return`${h24?p(h):h}:${p(d.getMinutes())}${secs?':'+p(d.getSeconds()):''}${ap}`};
// Bigger or smaller writing on the control pages: A- and A+ next to the title. Remembered on this PC.
addEventListener('DOMContentLoaded',()=>{const h=document.querySelector('header');if(!h||document.body.classList.contains('embed'))return;
  const z=()=>{let v=1;try{v=+localStorage.uiZoom||1}catch{}document.body.style.zoom=v;return v},set=d=>{const v=Math.max(.8,Math.min(1.8,Math.round((z()+d)*10)/10));try{localStorage.uiZoom=v}catch{}z();dispatchEvent(new Event('resize'))};
  const w=el('span','zoom');for(const[t,d,n]of[['A−',-.1,'Smaller writing'],['A+',.1,'Bigger writing']]){const b=el('button','',t);b.type='button';b.title=n;b.setAttribute('aria-label',n);b.onclick=()=>set(d);w.append(b)}h.append(w);z()});
const initials=n=>(n||'').replace(/^(pastor|rev\.?|dr\.?|bishop|apostle|prophet|elder|deacon|mr\.?|mrs\.?|ms\.?)\s+/i,'').split(/\s+/).slice(0,2).map(w=>w[0]||'').join('').toUpperCase();
// Twi, Ga and Ewe letters are missing from the main fonts, so those lines switch font as a whole.
const localFont=t=>/[ɛɔƐƆŋŊɖƉƒƑɣƔʋƲ]/.test(t)?'NotoSans':'';
const slidesOf=t=>(t||'').replace(/\r/g,'').split(/\n\s*\n/).map(x=>x.trim()).filter(Boolean);
function qr(text,size){const q=qrcode(0,'M');q.addData(text);q.make();const n=q.getModuleCount();let d='';for(let y=0;y<n;y++)for(let x=0;x<n;x++)if(q.isDark(y,x))d+=`M${x+3} ${y+3}h1v1h-1z`;
  const w=el('div','qr');w.style.cssText=`width:${size}px;height:${size}px;background:#fff`;w.innerHTML=`<svg width="100%" height="100%" viewBox="0 0 ${n+6} ${n+6}" shape-rendering="crispEdges"><path d="${d}" fill="#000"/></svg>`;return w}
// Bible search with type-ahead. Typing a book fills in its name, then chapters and verses are suggested.
// Up and down choose, Tab completes, Enter shows the chosen verse, Esc closes. pick(verse) is called to show one.
function bibleSearch(q,box,ver,pick,more=()=>''){let items=[],at=-1,seq=0,t,last='';
  const draw=()=>{box.replaceChildren(...items.map((x,i)=>{const b=el('button','sug'+(i===at?' at':''));b.type='button';b.tabIndex=-1;
      if(x.book){b.append(el('b','',x.book.name),el('span','',`${x.book.chapters} chapter${x.book.chapters>1?'s':''}`));b.onclick=()=>{q.value=x.book.name+' ';q.focus();run()}}
      else{b.append(el('b','',x.v.ref+(x.v.near?'  (same meaning)':'')),el('span','',x.v.text));b.onclick=()=>pick(x.v)}
      return b}));box.hidden=!items.length&&!box.dataset.note;if(box.dataset.note)box.append(el('p','mini',box.dataset.note));box.querySelector('.at')?.scrollIntoView({block:'nearest'})};
  async function run(fill){const text=q.value,n=++seq;if(!text.trim()){items=[];box.dataset.note='';return draw()}
    const r=await fetch(`/api/bible?type=1&q=${encodeURIComponent(text)}&v=${ver()}${more()}`).then(r=>r.json()).catch(()=>({books:[],verses:[],error:'The stream app is not running'}));if(n!==seq)return;
    items=[...r.books.map(b=>({book:b})),...r.verses.map(v=>({v}))];at=items.length?0:-1;box.dataset.note=r.note||r.error||(!items.length&&text.trim().length>2?'Nothing found':'');
    const b=r.books[0];if(fill&&b&&r.books.length&&q.selectionEnd===text.length){const low=text.toLowerCase().replace(/\s+/g,''),name=b.name;if(name.toLowerCase().replace(/\s+/g,'').startsWith(low)&&name.length>text.length){q.value=name;q.setSelectionRange(text.length,name.length)}}
    draw()}
  q.setAttribute('autocomplete','off');q.setAttribute('spellcheck','false');
  q.addEventListener('input',e=>{const add=e.inputType?.startsWith('insert')&&q.value.length>last.length;last=q.value;clearTimeout(t);t=setTimeout(()=>run(add),90)});
  q.addEventListener('keydown',e=>{if(e.key==='ArrowDown'||e.key==='ArrowUp'){if(!items.length)return;e.preventDefault();at=(at+(e.key==='ArrowDown'?1:-1)+items.length)%items.length;draw()}
    else if(e.key==='Tab'&&q.selectionStart!==q.selectionEnd){e.preventDefault();q.value=q.value+' ';q.setSelectionRange(q.value.length,q.value.length);run()}
    else if(e.key==='Tab'&&items[at]?.book){e.preventDefault();q.value=items[at].book.name+' ';run()}
    else if(e.key==='Enter'){e.preventDefault();const x=items[at];if(x?.book){q.value=x.book.name+' ';run()}else if(x)pick(x.v)}
    else if(e.key==='Escape'){items=[];box.dataset.note='';draw()}});
  q.addEventListener('focus',()=>{if(q.value.trim())run()});
  return{run,clear(){q.value='';items=[];box.dataset.note='';draw()},next(by){if(!items.length)return;at=Math.max(0,Math.min(items.length-1,at+by));draw();return items[at]?.v}}}
async function bibleVersions(sel,value){const r=await fetch('/api/bibles').then(r=>r.json()).catch(()=>({versions:[]}));const groups={};
  for(const v of r.versions){const g=v.mine?'Added by you':v.lang==='English'?'English':'Other languages';(groups[g]||=[]).push(v)}
  sel.replaceChildren(...['English','Other languages','Added by you'].filter(g=>groups[g]).map(g=>{const o=el('optgroup');o.label=g;o.append(...groups[g].map(v=>new Option(`${v.name} (${v.abbr})`,v.id)));return o}));if(value)sel.value=value;if(!sel.value)sel.value='kjv';return r.versions}
// Song search with type-ahead, like the Bible search. Finds titles and the words of every slide.
// Up and down choose, Enter shows the chosen slide on screen, Esc closes. pick(song index, slide) shows one; online(text) searches lyrics online.
function songSearch(q,box,list,pick,online){let items=[],at=-1,t;
  const norm=x=>(x||'').toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g,'').replace(/[^a-z0-9\s]/g,' ').replace(/\s+/g,' ').trim();
  const draw=()=>{box.replaceChildren(...items.map((x,i)=>{const b=el('button','sug'+(i===at?' at':''));b.type='button';b.tabIndex=-1;
      if(x.web){b.append(el('b','','Search online: '+x.web),el('span','','Get the words from the internet'));b.onclick=()=>online(x.web)}
      else{b.append(el('b','',x.title+(x.n>1?`  (slide ${x.slide+1})`:'')),el('span','',x.text));b.onclick=()=>pick(x.i,x.slide)}
      return b}));box.hidden=!items.length;box.querySelector('.at')?.scrollIntoView({block:'nearest'})};
  function run(){const w=norm(q.value);if(!w){items=[];return draw()}const words=w.split(' '),out=[];
    list().forEach((s,i)=>{const sl=slidesOf(s.text),title=norm(s.title),tScore=title.startsWith(w)?3:title.includes(w)?2:words.every(x=>title.includes(x))?1.5:0;
      sl.forEach((x,j)=>{const n=norm(x);let sc=n.includes(w)?2:words.every(y=>n.includes(y))?1:0;if(tScore&&j===0)sc=Math.max(sc,tScore+1);if(sc)out.push({i,slide:j,n:sl.length,title:s.title,text:x.split('\n').slice(0,2).join(' / '),sc})});
      if(tScore&&!sl.length)out.push({i,slide:0,n:0,title:s.title,text:'No words yet',sc:tScore})});
    items=out.sort((a,b)=>b.sc-a.sc).slice(0,30);if(online&&w.length>2)items.push({web:q.value.trim()});at=items.length?0:-1;draw()}
  q.setAttribute('autocomplete','off');q.setAttribute('spellcheck','false');
  q.addEventListener('input',()=>{clearTimeout(t);t=setTimeout(run,60)});
  q.addEventListener('keydown',e=>{if(e.key==='ArrowDown'||e.key==='ArrowUp'){if(!items.length)return;e.preventDefault();at=(at+(e.key==='ArrowDown'?1:-1)+items.length)%items.length;draw()}
    else if(e.key==='Enter'){e.preventDefault();const x=items[at];if(x?.web)online(x.web);else if(x)pick(x.i,x.slide)}
    else if(e.key==='Escape'){items=[];draw()}});
  q.addEventListener('focus',()=>{if(q.value.trim())run()});
  return{run,clear(){q.value='';items=[];draw()}}}
// Giving QR code: your link, the giving details as text (a phone shows them when scanned), or your own QR picture.
function givingQR(g,size){const how=g.qr||(g.link?'link':'none');
  if(how==='picture'&&S.media.qr){const i=Object.assign(new Image(),{src:S.media.qr,alt:''});i.style.width=i.style.height=size+'px';return i}
  if(how==='link'&&g.link)return qr(g.link,size);
  if(how==='details'){const t=[g.title,...g.items.filter(i=>i.v).map(i=>`${i.k}: ${i.v}`),g.link||''].filter(Boolean).join('\n');return t?qr(t,size):null}
  return null}
// Text size and fonts for the graphics on screen. The same controls in Stream control, the dock and Graphics Studio.
let pcFonts=null;
async function textControls(box){const t={...S.studio.text},save=()=>post('/api/settings',{studio:{text:t}});if(!pcFonts)pcFonts=await fetch('/api/fonts').then(r=>r.json()).then(r=>r.pc).catch(()=>[]);
  const L=(txt,x)=>{const l=el('label','',txt);l.append(x);return l},sl=(k,n)=>{const r=el('input');r.type='range';r.min=60;r.max=180;r.step=5;r.value=t[k]||100;const l=L(`${n}: ${r.value}%`,r);r.oninput=()=>l.firstChild.textContent=`${n}: ${r.value}%`;r.onchange=()=>{t[k]=+r.value;save()};return l};
  const fp=(k,n)=>{const s=el('select'),g=(lab,l)=>{const o=el('optgroup');o.label=lab;o.append(...l.map(x=>new Option(x,x)));return o};s.append(new Option('Normal font of the look',''),g('Built in',['Urbanist','Saira','Newsreader','Archivo','NotoSans']),...((S.fonts||[]).length?[g('Added by you',S.fonts.map(fontName))]:[]),g('On this PC',pcFonts));s.value=t[k]||'';s.onchange=()=>{t[k]=s.value;save()};const l=L(n,s);l.style.gridColumn='span 2';return l};
  const SZ={scale:'All writing',verse:'Bible verses',lyrics:'Lyrics',lower:'Lower thirds',giving:'Giving',notes:'Sermon notes',quote:'Quotes',announce:'Announcements',card:'Title cards',ticker:'Ticker',clock:'Clock',screen:'Room screen',stage:'Stage screen'};
  const f=el('div','f');f.append(...Object.entries(SZ).map(([k,n])=>sl(k,n)),fp('font','Font for verses and lyrics'),fp('head','Font for names and titles'));
  const back=el('button','','Back to normal sizes');back.type='button';back.onclick=()=>{for(const k in SZ)t[k]=100;t.other=100;save().then(()=>textControls(box))};
  box.replaceChildren(f,back,el('p','mini','To add your own font files, open Graphics, Text and fonts.'))}
// Where and how the Bible search looks. Remembered on this PC. Returns the settings as part of a link.
const FIND={in:{all:'Whole Bible',ot:'Old Testament',nt:'New Testament',law:'Law (Genesis to Deuteronomy)',history:'History',poetry:'Job to Song of Solomon',psalms:'Psalms',proverbs:'Proverbs',prophets:'Prophets',gospels:'Gospels',letters:'Letters'},how:{all:'These words, then the same meaning',phrase:'Exactly these words',meaning:'Same meaning, any words'}};
const findSet=()=>{try{return{in:'all',how:'all',...JSON.parse(localStorage.bibleFind||'{}')}}catch{return{in:'all',how:'all'}}},findQuery=()=>{const f=findSet();return`&in=${f.in}&how=${f.how}`};
function findControls(done){const d=el('div','f'),f=findSet();for(const[k,n]of[['in','Look in'],['how','Find']]){const s=el('select'),l=el('label','',n);s.append(...Object.entries(FIND[k]).map(([v,t])=>new Option(t,v)));s.value=f[k];s.onchange=()=>{const x={...findSet(),[k]:s.value};try{localStorage.bibleFind=JSON.stringify(x)}catch{}done()};l.append(s);d.append(l)}return d}
// Send files one by one. what: 'bibles/add' or 'song/file'.
async function sendFiles(what,files,say,extra=()=>''){let last=null;for(const f of files){say('Reading '+f.name);const r=await fetch(`/api/${what}?name=${encodeURIComponent(f.name)}${extra(f)}`,{method:'POST',headers:{'X-Naija':'1'},body:f}).then(r=>r.json()).catch(()=>({error:'The stream app is not running'}));say(r.ok||r.error,!!r.error);if(!r.error)last=r;else if(files.length>1)await new Promise(r=>setTimeout(r,2500))}return last}
// Slides from a PDF or pictures. A PDF is turned into pictures here in the browser with PDF.js (Mozilla), one per page; nothing leaves this computer.
// Returns the name the slides got, or nothing when it did not work.
async function addSlides(files,name,say){files=[...files];if(!files.length)return;const pdf=files.find(f=>/\.pdf$/i.test(f.name)||f.type==='application/pdf');
  const deck=(name||'').trim()||(pdf||files[0]).name.replace(/\.[^.]+$/,'');let got='';
  const up=async(blob,i,last)=>{const r=await fetch(`/api/decks/add?deck=${encodeURIComponent(deck)}&page=${i}${i===1?'&new=1':''}${last?'&last=1':''}`,{method:'POST',headers:{'X-Naija':'1'},body:blob}).then(r=>r.json()).catch(()=>({error:'The stream app is not running'}));if(r.error)throw new Error(r.error);got=r.deck};
  try{if(pdf){say('Opening '+pdf.name);let lib;try{lib=await import('/pdf/pdf.mjs')}catch{throw new Error('This browser cannot read PDF files. Open Graphics in Chrome, Edge or Firefox and add it there.')}
      lib.GlobalWorkerOptions.workerSrc='/pdf/pdf.worker.mjs';const doc=await lib.getDocument({data:new Uint8Array(await pdf.arrayBuffer())}).promise,n=Math.min(doc.numPages,300);
      for(let i=1;i<=n;i++){say(`Making slide ${i} of ${n}`);const pg=await doc.getPage(i),v=pg.getViewport({scale:1}),vp=pg.getViewport({scale:Math.min(1920/v.width,1080/v.height)}),c=document.createElement('canvas');c.width=Math.round(vp.width);c.height=Math.round(vp.height);
        const x=c.getContext('2d');x.fillStyle='#fff';x.fillRect(0,0,c.width,c.height);await pg.render({canvasContext:x,canvas:c,viewport:vp}).promise;await up(await new Promise(r=>c.toBlob(r,'image/jpeg',.9)),i,i===n)}
      say(`${n} slides added: ${got}`+(doc.numPages>300?'. Only the first 300 pages.':''))}
    else{const pics=files.filter(f=>/^image\/(png|jpeg|webp)$/.test(f.type)).sort((a,b)=>a.name.localeCompare(b.name,undefined,{numeric:true}));if(!pics.length)throw new Error('Use a PDF, or PNG, JPG or WebP pictures. PowerPoint: save it as PDF first.');
      for(let i=0;i<pics.length;i++){say(`Adding slide ${i+1} of ${pics.length}`);await up(pics[i],i+1,i===pics.length-1)}say(`${pics.length} slides added: ${got}`)}
    return got}catch(e){say(String(e.message||e),true)}}
function dropZone(d,run){d.ondragover=e=>{e.preventDefault();d.classList.add('over')};d.ondragleave=()=>d.classList.remove('over');d.ondrop=e=>{e.preventDefault();d.classList.remove('over');run([...e.dataTransfer.files])}}
