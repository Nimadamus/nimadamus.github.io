function renderBlog(html) {
  // Templates parse the existing publications without loading their scripts or images.
  const template = document.createElement('template');
  template.innerHTML = html;
  const source = template.content;

    const rows = [];
    for (const post of source.querySelectorAll('.blog-post[id]')) {
      const title = post.querySelector('h2')?.textContent.trim();
      const match = title?.match(/^(?:Free )?(NFL|NHL|NBA|MLB|NCAAF|NCAAB|Soccer) Picks?:\s*(.+)/i);
      const stamp=post.querySelector('.post-time')?.textContent.match(/(January|February|March|April|May|June|July|August|September|October|November|December) (\d{1,2})(?:st|nd|rd|th)?,? \d{4}/i);
      const date = stamp ? ['',String(new Date(stamp[1]+' 1, 2000').getMonth()+1).padStart(2,'0'),stamp[2].padStart(2,'0')] : post.id.match(/^post-\d{4}(\d\d)(\d\d)/);
      if (!title || !date) continue;
      const row = document.createElement('a');
      row.href = 'blog.html#' + encodeURIComponent(post.id);
      row.title = title;
      const [event, pick] = (match?.[2] || title).split(', ');
      const sport = (match?.[1] || 'Pick').toUpperCase();

      for (const value of [sport,event,(pick || '').replace('Moneyline','ML'),date[1]+'/'+date[2],'›']) {
        const cell = document.createElement('span');
        cell.textContent = value;
        if (!row.children.length) { cell.dataset.sport=sport; } row.append(cell);
      }
      rows.push(row);
      if (rows.length === 4) break;
    }
    if (rows.length) document.querySelector('#picks').replaceChildren(...rows);
}

// The same job publishes both files. Reject mixed versions during a deployment.
async function refreshRecord() {
  const options = {cache:'no-cache', priority:'low'};
  const {overall,by_sport} = await (await fetch('data/records_totals.json',options)).json();
  const stats = document.querySelector('#stats');
  const nfl = by_sport?.NFL?.record;
  if (!/^\d+-\d+-\d+$/.test(nfl)) return;
  if (stats.dataset.nfl === nfl && stats.dataset.record === overall.record && Number(stats.dataset.units) === overall.units) return;
  const rows = await (await fetch('all-records.json',options)).json();
  if (rows.length !== overall.bets) return;
  const football = {W:0,L:0,P:0};
  const monthly = new Map();
  const tally = {W:0,L:0,P:0};
  for (const row of rows) {
    const [month,day,year] = row.Date.split('/').map(Number);
    if (!year || !day || !month || month>12 || !Object.hasOwn(tally,row.Result)) return;
    tally[row.Result]++;
    if(row.Sport==='NFL') football[row.Result]++;
    const key = Date.UTC(year,month-1,1);
    monthly.set(key,(monthly.get(key)||0)+Number(row.ProfitLoss));
  }
  if([football.W,football.L,football.P].join('-')!==nfl) return;
  const record = [tally.W,tally.L,tally.P].join('-');
  const rate = (100*tally.W/(tally.W+tally.L)).toFixed(1)+'%';
  const months = [...monthly.keys()].sort((a,b)=>a-b);
  let units = 0;
  const series = months.map(key=>units+=monthly.get(key));
  if (record !== overall.record || months.length<2 || !Number.isFinite(units)
      || Math.abs(units-overall.units) > .005) return;
  const label = key=>new Date(key).toLocaleDateString('en-US',{month:'long',year:'numeric',timeZone:'UTC'});
  const period = label(months[0])+' – '+label(months.at(-1));
  const low = Math.min(...series), range = Math.max(...series)-low || 1;
  const dots = series.map((v,i)=>[5+490*i/(series.length-1),76-(v-low)*68/range]);
  const line = dots.map(([x,y])=>x.toFixed(1)+','+y.toFixed(1)).join(' ');
  const [w,l,p] = record.split('-');
  stats.title = 'Cumulative units by month, '+period+' · '+p+' pushes';
  stats.innerHTML = `<small>Cumulative units</small>
    <svg viewBox="0 0 500 85" role="img" aria-label="Cumulative units by month" preserveAspectRatio="none">
    <defs><linearGradient id="fill" x2="0" y2="1"><stop stop-color="#008cff"/><stop offset="1" stop-color="#007fff" stop-opacity="0"/></linearGradient></defs>
    <polygon points="5,85 ${line} 495,85" fill="url(#fill)"/>
    <polyline points="${line}" fill="none" stroke="#c2ffff" stroke-width="2.5"/>
    ${dots.map(([x,y])=>`<circle cx="${x}" cy="${y}" r="3.2" fill="white"/>`).join('')}</svg>
    <div><span>W – L<b>${w} – ${l}</b></span><span>Win %<b>${rate}</b></span><span class="nfl-record" title="NFL wins, losses and pushes">NFL Record<b>${nfl.replaceAll('-','–')}</b></span></div>`;
}
// Navigation
const menu = document.querySelector('header button');
const nav = document.querySelector('#navigation');
function closeMenu() {
  nav.querySelectorAll('details').forEach(d=>d.open=false);
  menu.setAttribute('aria-expanded','false');
}
menu.onclick=()=>menu.getAttribute('aria-expanded')==='true'?closeMenu():menu.setAttribute('aria-expanded','true');
document.addEventListener('click',e=>{
  if (!e.target.closest('header')) closeMenu();
  else nav.querySelectorAll('details').forEach(d=>{if(!d.contains(e.target)) d.open=false});
});
document.addEventListener('keydown',e=>{
  if(e.key==='Escape'){
    const current=nav.querySelector('details[open]');
    if(current){current.open=false;current.querySelector('summary').focus()}
    else if(menu.getAttribute('aria-expanded')==='true'){closeMenu();menu.focus()}
  }
});
async function publication(name) {
  const response = await fetch(name+'.html', {priority:'low',cache:'no-cache'});
  if (!response.ok) return '';
  if (name !== 'blog' || !response.body) return response.text();
  // Stop after the leading posts instead of downloading the archive.
  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  let body = '';
  while (true) {
    const {value,done} = await reader.read();
    if (done) return body + decoder.decode();
    body += decoder.decode(value,{stream:true});
    if (body.split('class="blog-post"').length >= 7) {
      reader.cancel();
      return body;
    }
  }
}
if (/^https?:$/.test(location.protocol)) {
  // Leave the published fallback intact when a feed is unavailable.
  publication('blog').then(data=>{if(data) renderBlog(data)}).catch(()=>{});
  refreshRecord().catch(()=>{});
}
