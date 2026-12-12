// Reads public Twitch chat without any login. Subs, gifts and raids appear here too.
const chatSubs=[],noticeSubs=[];const onChat=f=>chatSubs.push(f),onNotice=f=>noticeSubs.push(f);
let tws,twc='';
const COLORS=['#7FE3B0','#FFB27A','#8FC7FF','#FFD95A','#FF9DBE','#C3B6FF'];
function twitch(ch){twc=ch;if(tws){tws.onclose=null;tws.close();tws=null}if(!ch)return;
  const w=tws=new WebSocket('wss://irc-ws.chat.twitch.tv:443');
  w.onopen=()=>{w.send('CAP REQ :twitch.tv/tags twitch.tv/commands');w.send('NICK justinfan'+(10000+Math.floor(Math.random()*80000)));w.send('JOIN #'+ch)};
  w.onclose=()=>setTimeout(()=>twc===ch&&twitch(ch),4000);
  w.onmessage=e=>e.data.split('\r\n').forEach(l=>{if(l.startsWith('PING'))return w.send('PONG :tmi.twitch.tv');
    const m=l.match(/^@(\S+) :(\S+) (PRIVMSG|USERNOTICE) #\S+(?: :(.*))?$/);if(!m)return;
    const t=Object.fromEntries(m[1].split(';').map(x=>{const i=x.indexOf('=');return[x.slice(0,i),x.slice(i+1)]})),n=t['display-name']||m[2].split('!')[0];
    if(m[3]==='PRIVMSG')chatSubs.forEach(f=>f(n,m[4]||'',COLORS[[...n].reduce((a,c)=>a+c.charCodeAt(0),0)%COLORS.length]));
    else noticeSubs.forEach(f=>f(t['msg-id'],n,t))})}
onState(s=>{const c=(s.twitch||'').replace(/^@|.*\//g,'').toLowerCase().replace(/[^a-z0-9_]/g,'');if(c!==twc)twitch(c)});
