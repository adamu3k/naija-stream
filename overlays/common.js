// Live settings from the control panel. Every page listens here.
const Q=new URLSearchParams(location.search);
const el=(t,c,txt)=>{const e=document.createElement(t);if(c)e.className=c;if(txt!=null)e.textContent=txt;return e};
let S=null; const subs=[];
function onState(f){subs.push(f);if(S)f(S)}
const ALSO=document.currentScript?.dataset.also||'';      // extra news this page wants
const evs=[]; function onEvent(f){evs.push(f)}
(function connect(){
  const es=new WebSocket(`ws://${location.host}/api/events${ALSO?'?also='+ALSO:''}`);
  es.onmessage=m=>{const d=JSON.parse(m.data);
    if(d.type==='state'){S=d.state;subs.forEach(f=>f(S))} else evs.forEach(f=>f(d))};
  es.onclose=()=>setTimeout(connect,2000);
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

// Colours for this game, with your own accent on top.
function theme(game){const g=S.games[game]||S.games.variety,r=document.documentElement.style;r.setProperty('--accent',S.accents[game]||g.accent);for(const k of['a2','ink','ink2','soft'])r.setProperty('--'+k,g[k]);
  const gl=g.kind==='church'&&S.studio?.look==='glory';document.body.classList.toggle('glory',gl);
  if(gl)for(const[k,v]of Object.entries({accent:'#F2B451',a2:'#FFE08C',ink:'#5A0707',ink2:'#8E120E',soft:'#FFD9A0'}))r.setProperty('--'+k,v);
  document.body.classList.toggle('church',g.kind==='church');document.body.classList.toggle('still',!S.motion);return g}
const initials=n=>(n||'').replace(/^(pastor|rev\.?|dr\.?|bishop|apostle|prophet|elder|deacon|mr\.?|mrs\.?|ms\.?)\s+/i,'').split(/\s+/).slice(0,2).map(w=>w[0]||'').join('').toUpperCase();
// Twi, Ga and Ewe letters are missing from the main fonts, so those lines switch font as a whole.
const localFont=t=>/[ɛɔƐƆŋŊɖƉƒƑɣƔʋƲ]/.test(t)?'NotoSans':'';
const slidesOf=t=>(t||'').replace(/\r/g,'').split(/\n\s*\n/).map(x=>x.trim()).filter(Boolean);
function qr(text,size){const q=qrcode(0,'M');q.addData(text);q.make();const n=q.getModuleCount();let d='';for(let y=0;y<n;y++)for(let x=0;x<n;x++)if(q.isDark(y,x))d+=`M${x+3} ${y+3}h1v1h-1z`;
  const w=el('div','qr');w.style.cssText=`width:${size}px;height:${size}px;background:#fff`;w.innerHTML=`<svg width="100%" height="100%" viewBox="0 0 ${n+6} ${n+6}" shape-rendering="crispEdges"><path d="${d}" fill="#000"/></svg>`;return w}
// Bible search with type-ahead. Typing a book fills in its name, then chapters and verses are suggested.
// Up and down choose, Tab completes, Enter shows the chosen verse, Esc closes. pick(verse) is called to show one.
function bibleSearch(q,box,ver,pick){let items=[],at=-1,seq=0,t,last='';
  const draw=()=>{box.replaceChildren(...items.map((x,i)=>{const b=el('button','sug'+(i===at?' at':''));b.type='button';b.tabIndex=-1;
      if(x.book){b.append(el('b','',x.book.name),el('span','',`${x.book.chapters} chapter${x.book.chapters>1?'s':''}`));b.onclick=()=>{q.value=x.book.name+' ';q.focus();run()}}
      else{b.append(el('b','',x.v.ref),el('span','',x.v.text));b.onclick=()=>pick(x.v)}
      return b}));box.hidden=!items.length&&!box.dataset.note;if(box.dataset.note)box.append(el('p','mini',box.dataset.note));box.querySelector('.at')?.scrollIntoView({block:'nearest'})};
  async function run(fill){const text=q.value,n=++seq;if(!text.trim()){items=[];box.dataset.note='';return draw()}
    const r=await fetch(`/api/bible?type=1&q=${encodeURIComponent(text)}&v=${ver()}`).then(r=>r.json()).catch(()=>({books:[],verses:[],error:'The stream app is not running'}));if(n!==seq)return;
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
