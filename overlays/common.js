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
  document.body.classList.toggle('church',g.kind==='church');document.body.classList.toggle('still',!S.motion);return g}
const initials=n=>(n||'').replace(/^(pastor|rev\.?|dr\.?|bishop|apostle|prophet|elder|deacon|mr\.?|mrs\.?|ms\.?)\s+/i,'').split(/\s+/).slice(0,2).map(w=>w[0]||'').join('').toUpperCase();
// Twi, Ga and Ewe letters are missing from the main fonts, so those lines switch font as a whole.
const localFont=t=>/[ɛɔƐƆŋŊɖƉƒƑɣƔʋƲ]/.test(t)?'NotoSans':'';
const slidesOf=t=>(t||'').replace(/\r/g,'').split(/\n\s*\n/).map(x=>x.trim()).filter(Boolean);
function qr(text,size){const q=qrcode(0,'M');q.addData(text);q.make();const n=q.getModuleCount();let d='';for(let y=0;y<n;y++)for(let x=0;x<n;x++)if(q.isDark(y,x))d+=`M${x+3} ${y+3}h1v1h-1z`;
  const w=el('div','qr');w.style.cssText=`width:${size}px;height:${size}px;background:#fff`;w.innerHTML=`<svg width="100%" height="100%" viewBox="0 0 ${n+6} ${n+6}" shape-rendering="crispEdges"><path d="${d}" fill="#000"/></svg>`;return w}
